(() => {
    const metadata = document.querySelector('#evidence-types');
    const type = document.querySelector('[name="evidence_type"]');
    if (metadata && type) {
        const types = JSON.parse(metadata.textContent);
        const update = () => {
            const selected = types[type.value];
            if (!selected) return;
            const ifsg = ['IFSG_DAU', 'IFSG_NHAC'].includes(selected.code);
            for (const name of ['issuer_kind', 'issuer_name', 'participation_documented', 'valid_until']) {
                const input = document.querySelector(`[name="${name}"]`);
                if (!input) continue;
                if (name === 'issuer_name' && !document.querySelector('[name="issuer_kind"]')) continue;
                const show = name === 'participation_documented' ? selected.code === 'IFSG_NHAC' : name === 'valid_until' ? selected.expiry_required || Boolean(input.value) : ifsg;
                input.closest('div').hidden = !show;
            }
        };
        type.addEventListener('change', update);
        update();
    }
    const tools = document.querySelector('[data-baseline-tools]');
    if (!tools) return;
    tools.hidden = false;
    const rows = [...document.querySelectorAll('[data-sunday]')];
    for (const row of rows) row.querySelector('[data-sunday-select]').hidden = false;
    const filter = () => {
        for (const row of rows) {
            row.hidden = tools.querySelector('[data-unknown-only]').checked && row.querySelector('select').value !== 'unknown';
            if (row.hidden) row.querySelector('[data-sunday-select]').checked = false;
        }
    };
    tools.querySelector('[data-unknown-only]').addEventListener('change', filter);
    tools.querySelector('[data-bulk-apply]').addEventListener('click', () => {
        for (const row of rows) {
            if (row.querySelector('[data-sunday-select]').checked) {
                row.querySelector('select').value = tools.querySelector('[data-bulk-value]').value;
                row.querySelector('[data-sunday-select]').checked = false;
            }
        }
        filter();
    });
})();
