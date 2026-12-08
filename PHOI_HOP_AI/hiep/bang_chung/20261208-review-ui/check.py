from pathlib import Path
import json, os, sys, subprocess
from datetime import UTC, datetime
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'manage.py').is_file())
sys.path.insert(0,str(ROOT))
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
os.environ['DT05_SQL_HOST']='tcp:localhost,1433'
os.environ['DT05_TEST_DATABASE']='DT05_WORKFLOW_'+uuid4().hex[:10]
import django
from django.conf import settings
settings.DATABASE_CONNECTION_POOLING=False
settings.DATABASES['default']['OPTIONS']['connection_timeout']=30
settings.ALLOWED_HOSTS=['localhost','127.0.0.1','testserver']
settings.DEBUG=True
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connections
from django.test import Client
from django.test.runner import DiscoverRunner
from django.test.testcases import LiveServerThread
from django.urls import reverse
from lichca.models import Employee, Assignment, Evidence, EvidenceSubmission, Shift, SwapRequest
from lichca.services import create_shift, assign_employee, publish_shift, share_assignment, request_swap, respond_swap
from lichca.profile_services import submit_evidence, submission_token
from lichca.test_assignments import seed_ca01, make_hr, berlin_time
from lichca.test_self_service import self_values, PDF_BYTES
class FrozenTemplateDateTime(datetime):
    @classmethod
    def now(cls,tz=None):
        value=datetime(2026,11,20,8,tzinfo=UTC)
        return value.astimezone(tz) if tz else value.replace(tzinfo=None)
runner=DiscoverRunner(verbosity=0,interactive=False)
old=runner.setup_databases()
server=None
try:
    with TemporaryDirectory(prefix='dt05-workflow-evidence-') as files, patch('django.utils.timezone.now',return_value=datetime(2026,11,20,8,tzinfo=UTC)), patch('django.template.defaulttags.datetime',FrozenTemplateDateTime):
        storage=EvidenceSubmission._meta.get_field('attachment').storage
        with patch.object(storage,'_location',files):
            storage.__dict__.pop('base_location',None);storage.__dict__.pop('location',None)
            manager,ca01=seed_ca01()
            users={}
            for code in ('NV01','NV02','NV04'):
                employee=Employee.objects.get(code=code)
                user=get_user_model().objects.create_user(username='flow_'+code)
                employee.user=user;employee.save(update_fields=['user']);users[code]=user
            hr=make_hr(ca01.branch)
            def new_assignment(code,day,employee):
                shift=create_shift(manager,code=code,branch=ca01.branch,position=ca01.position,
                    start_at=berlin_time(11,day,9),end_at=berlin_time(11,day,17,30),required_count=1,
                    breaks=[(berlin_time(11,day,12),berlin_time(11,day,12,30))])
                assignment,_=assign_employee(manager,code,employee)
                publish_shift(manager,code)
                return assignment
            first=new_assignment('WF24',24,'NV01')
            target=Assignment.objects.get(shift__code='CA03')
            share_assignment(users['NV04'],target.public_code,available=True)
            pending=request_swap(users['NV01'],first.public_code,target.public_code)
            respond_swap(users['NV04'],pending.pk,accept=True)
            second=new_assignment('WF26',26,'NV01')
            second_target=new_assignment('WF27',27,'NV04')
            share_assignment(users['NV04'],second_target.public_code,available=True)
            waiting=request_swap(users['NV01'],second.public_code,second_target.public_code)
            owner=Employee.objects.get(code='NV02')
            training=submit_evidence(users['NV02'],expected_state=submission_token(owner),
                attachment=SimpleUploadedFile('doi-chieu.pdf',PDF_BYTES,content_type='application/pdf'),
                **self_values(reference='WF-TRAINING',code='IFSG_NHAC'))
            document=submit_evidence(users['NV02'],expected_state=submission_token(owner),
                **self_values(reference='WF-DOCUMENT'))
            clients={}
            for role,user in {'manager':manager,'hr':hr,'employee':users['NV01'],'partner':users['NV04'],'nv02':users['NV02']}.items():
                client=Client();client.force_login(user);clients[role]=client
            cases=[
                ('ledger','manager','/lich/?tuan=2026-11-23&view=list'),
                ('calendar','manager','/lich/?tuan=2026-11-23&view=week'),
                ('create','manager','/ca/tao/?day=2026-11-24'),
                ('hr-rules','hr',reverse('lichca:employee_compliance',args=[owner.pk])),
                ('open-shifts','employee','/ca-mo/'),
                ('assignment','manager',reverse('lichca:shift_detail',args=[ca01.pk])),
                ('published','manager',reverse('lichca:shift_detail',args=[first.shift_id])),
                ('swap-select','employee',reverse('lichca:swap_create',args=[second.public_code])),
                ('swap-list','employee',reverse('lichca:swap_list')),
                ('swap-management','manager',reverse('lichca:swap_management')),
                ('swap-partner','partner',reverse('lichca:swap_detail',args=[waiting.pk])),
                ('swap-decision','manager',reverse('lichca:swap_detail',args=[pending.pk])),
                ('review-queue','hr',reverse('lichca:evidence_queue')),
                ('review-document','hr',reverse('lichca:evidence_review',args=[document.pk])),
                ('review-training','hr',reverse('lichca:evidence_review',args=[training.pk])),
                ('submit-profile','nv02',reverse('lichca:evidence_submit')),
            ]
            server=LiveServerThread('127.0.0.1',StaticFilesHandler);server.start();server.is_ready.wait()
            if server.error:raise server.error
            payload={'base':f'http://127.0.0.1:{server.port}','cookies':{k:c.cookies[settings.SESSION_COOKIE_NAME].value for k,c in clients.items()},
                'cookieName':settings.SESSION_COOKIE_NAME,'cases':cases,
                'assignmentPath':reverse('lichca:shift_detail',args=[ca01.pk]),'selectPath':reverse('lichca:swap_create',args=[second.public_code]),'targetCode':second_target.public_code,
                'pendingPath':reverse('lichca:swap_detail',args=[pending.pk]),'waitingPath':reverse('lichca:swap_detail',args=[waiting.pk]),
                'trainingPath':reverse('lichca:evidence_review',args=[training.pk]),'documentPath':reverse('lichca:evidence_review',args=[document.pk])}
            Path(__file__).with_name('browser-input.json').write_text(json.dumps(payload),encoding='utf-8')
            result=subprocess.run(['node',str(Path(__file__).with_name('browser-check.cjs'))],cwd=ROOT,timeout=300)
            if result.returncode:raise SystemExit(result.returncode)
            if os.getenv('WORKFLOW_TRAINING_ONLY'):
                training.refresh_from_db()
                assert training.status==EvidenceSubmission.Status.APPROVED
                assert Evidence.objects.filter(reference=training.reference).count()==1
                print('SQL VERIFIED: IfSG checkbox label and validation; one approved evidence persisted.',flush=True)
            else:
                ca01.refresh_from_db();pending.refresh_from_db();waiting.refresh_from_db();training.refresh_from_db();document.refresh_from_db()
                assert ca01.assignment_set.count()==2 and ca01.status==Shift.Status.PUBLISHED
                assert pending.status==SwapRequest.Status.APPROVED
                assert waiting.status==SwapRequest.Status.REJECTED
                assert document.status==EvidenceSubmission.Status.RETURNED
                assert training.status==EvidenceSubmission.Status.APPROVED
                assert Evidence.objects.filter(reference=training.reference).count()==1
                first.refresh_from_db();target.refresh_from_db()
                assert first.employee.code=='NV04' and target.employee.code=='NV01'
                assert SwapRequest.objects.filter(assignment_a=second,assignment_b=second_target).count()==1
                print('SQL VERIFIED: ca 2/2 and published; both swap owners exchanged; return/approve decisions persisted once; duplicate send kept one request.',flush=True)
finally:
    if server:server.terminate();server.join()
    connections.close_all();runner.teardown_databases(old)
