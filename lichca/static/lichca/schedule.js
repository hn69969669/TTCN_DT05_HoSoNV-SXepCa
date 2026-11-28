(() => {
    const form = document.querySelector('[data-schedule-editor]');
    if (!form) return;
    const rows = form.querySelector('[data-break-rows]');
    const preview = form.querySelector('[data-schedule-preview]');
    let timer;
    let revision = 0;
    const formatMinutes = value => {
        const hours = Math.floor(value / 60);
        const minutes = Math.round((value % 60) * 100) / 100;
        return [hours ? `${hours} giờ` : '', minutes ? `${minutes} phút` : ''].filter(Boolean).join(' ') || '0 phút';
    };
    function renderRows() {
        for (const row of rows.children) {
            const duration = row.querySelector('[name$="-duration"]');
            const deleted = row.querySelector('[name$="-DELETE"]').checked;
            const custom = duration.value === 'custom';
            row.querySelector('[data-custom-minutes]').hidden = !custom;
            row.querySelector('[name$="-custom_minutes"]').disabled = !custom || deleted;
            row.classList.toggle('deleted', deleted);
            const start = row.querySelector('[name$="-start"]').value;
            const minutes = duration.value === 'custom' ? Number(row.querySelector('[name$="-custom_minutes"]').value) : Number(duration.value);
            const endLabel = row.querySelector('[data-break-end]');
            if (start && minutes > 0) {
                const end = new Date(new Date(start).getTime() + minutes * 60000);
                endLabel.textContent = `Kết thúc nghỉ ${new Intl.DateTimeFormat('vi-VN', {timeZone:'Europe/Berlin', dateStyle:'short', timeStyle:'short'}).format(end)}`;
            } else if (duration.value === 'stored' && row.dataset.storedEnd) {
                endLabel.textContent = `Kết thúc nghỉ ${new Intl.DateTimeFormat('vi-VN', {timeZone:'Europe/Berlin', dateStyle:'short', timeStyle:'short'}).format(new Date(row.dataset.storedEnd))}`;
            } else endLabel.textContent = '';
        }
    }
    async function refresh() {
        const current = ++revision;
        if (!['day', 'start_time', 'end_time'].every(name => form.elements[name].value)) {
            preview.textContent = 'Nhập ngày và giờ để xem tổng thời gian.';
            return null;
        }
        const data = new FormData(form);
        data.set('action', 'preview');
        try {
            const response = await fetch(form.getAttribute('action') || location.href, {method:'POST', body:data, headers:{'X-Requested-With':'XMLHttpRequest'}});
            if (!response.ok) throw new Error();
            const result = await response.json();
            if (current !== revision) return;
            preview.replaceChildren();
            if (result.valid && result.summary) {
                preview.append(`Kết thúc ${result.summary.end_label} · Có mặt ${formatMinutes(result.summary.gross)} · Nghỉ ${formatMinutes(result.summary.pause)} · Làm thực ${formatMinutes(result.summary.work)}`);
                for (const warning of result.summary.warnings) {
                    const p = document.createElement('p'); p.textContent = warning; preview.append(p);
                }
                for (const [index, row] of [...rows.children].entries()) {
                    const select = row.querySelector('[name$="-start"]');
                    const start = result.row_starts[index] || select.value;
                    select.replaceChildren(...result.choices.map(([value,label]) => new Option(label,value)));
                    if (start && ![...select.options].some(option => option.value === start)) {
                        const label = new Intl.DateTimeFormat('vi-VN', {timeZone:'Europe/Berlin', dateStyle:'short', timeStyle:'short'}).format(new Date(start));
                        select.add(new Option(label, start));
                    }
                    select.value = start;
                    row.dataset.storedEnd = result.row_ends[index] || '';
                }
                form.elements.break_day.value = result.break_day;
                renderRows();
            } else {
                const errors = [...Object.values(result.errors).flat(), ...result.break_errors.flatMap(row => Object.values(row).flat()), ...(result.non_form_errors || [])];
                preview.textContent = errors.join(' ') || 'Kiểm tra ngày, giờ và các khoảng nghỉ.';
            }
            return result;
        } catch {
            if (current === revision) preview.textContent = 'Chưa lấy được tổng thời gian. Bạn có thể lưu để kiểm tra dữ liệu.';
            return null;
        }
    }
    form.querySelector('[data-add-break]').addEventListener('click', async event => {
        event.preventDefault();
        clearTimeout(timer);
        const button = event.currentTarget;
        button.disabled = true;
        try {
            const result = await refresh();
            if (!result?.valid || !result.summary?.suggested_start) {
                preview.textContent = 'Hãy nhập giờ ca hợp lệ và dành đủ thời gian cho lần nghỉ mới.';
                return;
            }
            const total = form.querySelector('[name="breaks-TOTAL_FORMS"]');
            const html = form.querySelector('[data-break-template]').innerHTML.replaceAll('__prefix__', total.value);
            rows.insertAdjacentHTML('beforeend', html);
            total.value = Number(total.value) + 1;
            const row = rows.lastElementChild;
            const select = row.querySelector('[name$="-start"]');
            select.replaceChildren(...result.choices.map(([value,label]) => new Option(label,value)));
            if (![...select.options].some(option => option.value === result.summary.suggested_start)) {
                select.add(new Option('Giờ nghỉ đề xuất', result.summary.suggested_start));
            }
            select.value = result.summary.suggested_start;
            row.querySelector('[name$="-duration"]').value = '30';
            renderRows();
            select.focus();
            await refresh();
        } finally {
            button.disabled = false;
        }
    });
    form.addEventListener('input', () => {
        revision++;
        renderRows();
        clearTimeout(timer);
        timer = setTimeout(refresh, 250);
    });
    renderRows();
    refresh();
})();
