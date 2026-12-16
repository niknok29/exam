(function () {
  const form = document.querySelector('#answer-form');
  if (!form) return;
  const input = document.querySelector('#image-input');
  const paste = document.querySelector('#paste-image');
  const list = document.querySelector('#preview-list');
  const error = document.querySelector('#upload-error');
  let pending = [];

  function message(text) { error.textContent = text || ''; }
  function valid(file) { return file && ['image/png','image/jpeg'].includes(file.type); }
  function refreshInput() {
    const dt = new DataTransfer(); pending.forEach(f => dt.items.add(f)); input.files = dt.files;
  }
  function removePending(index, node) { pending.splice(index, 1); refreshInput(); node.remove(); }
  function addPreview(file) {
    const node = document.createElement('figure'); node.className = 'preview-item pending';
    const img = document.createElement('img'); img.alt = 'Yeni əlavə ediləcək şəkil'; img.src = URL.createObjectURL(file);
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'remove-image'; btn.textContent = 'Sil';
    btn.onclick = () => removePending(pending.indexOf(file), node);
    node.append(img, btn); list.append(node);
  }
  function addFiles(files) {
    message('');
    for (const file of files) {
      if (!valid(file)) { message('Yalnız PNG və JPEG şəkillərinə icazə verilir.'); continue; }
      pending.push(file); addPreview(file);
    }
    refreshInput();
  }
  input.addEventListener('change', e => { addFiles([...e.target.files]); });
  paste.addEventListener('click', async () => {
    try {
      if (navigator.clipboard && navigator.clipboard.read) {
        const items = await navigator.clipboard.read();
        const files = [];
        for (const item of items) for (const type of item.types) if (type.startsWith('image/')) files.push(await item.getType(type));
        if (files.length) return addFiles(files);
      }
      input.click();
    } catch (_) { message('Clipboard icazəsi alınmadı. Fayl seçimi ilə şəkil əlavə edin.'); input.click(); }
  });
  document.addEventListener('paste', e => {
    const files = [...(e.clipboardData?.items || [])].filter(i => i.kind === 'file' && i.type.startsWith('image/')).map(i => i.getAsFile()).filter(Boolean);
    if (files.length) { e.preventDefault(); addFiles(files); }
  });
  list.querySelectorAll('.preview-item[data-saved-id]').forEach(node => node.querySelector('.remove-image').onclick = () => { node.querySelector('input[name="keep_attachment"]').remove(); node.remove(); });
  list.addEventListener('click', e => { if (e.target.tagName === 'IMG') { const w=window.open('','_blank'); if(w) w.document.write('<img style="max-width:100%" src="'+e.target.src+'">'); } });
  form.addEventListener('submit', () => { refreshInput(); });
})();
