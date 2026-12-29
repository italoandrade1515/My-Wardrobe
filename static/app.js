const page = location.pathname.split('/')[1];
document.querySelectorAll('nav a').forEach(link => {
  if (link.pathname.split('/')[1] === (page === 'trip' ? 'trips' : page))
    link.setAttribute('aria-current','page');
});
document.querySelector('[data-confirm]')?.addEventListener('submit', event => {
  if (!confirm('Apagar a fotografia e retirar a peça dos looks e da mala?')) event.preventDefault();
});
const upload = document.querySelector('input[type=file]');
upload?.addEventListener('change', () => {
  let preview = document.querySelector('.preview');
  if (!preview) {
    preview = document.createElement('img');
    preview.className = 'preview';
    upload.after(preview);
  }
  preview.alt = 'Prévia indisponível neste navegador';
  if (upload.files[0]) preview.src = URL.createObjectURL(upload.files[0]);
});
// Deixe margem para os campos multipart no limite da função HTTP.
upload?.form.addEventListener('submit', async event => {
  const file = upload.files[0];
  const button = upload.form.querySelector('button');
  if (!file || file.size <= 4_000_000) {
    button.textContent = 'Salvando…';
    return;
  }
  event.preventDefault();
  if (button.disabled) return;
  const label = button.textContent;
  button.disabled = true;
  button.textContent = 'Reduzindo foto…';
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const scale = Math.min(1, 1600 / Math.max(image.width, image.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.86));
    if (!blob || blob.size > 4_000_000) throw new Error();
    const transfer = new DataTransfer();
    transfer.items.add(new File([blob], 'peca.jpg', {type: 'image/jpeg'}));
    upload.files = transfer.files;
    if (upload.files[0]?.size !== blob.size) throw new Error();
    button.disabled = false;
    upload.form.requestSubmit();
  } catch {
    button.disabled = false;
    button.textContent = label;
    alert('Não foi possível reduzir a foto neste navegador. Escolha um JPEG com até 4 MB.');
  } finally {
    URL.revokeObjectURL(url);
  }
});
