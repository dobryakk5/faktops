const mobileMenu = document.querySelector('.site-header__mobile');

mobileMenu.addEventListener('click', event => {
  if (event.target.closest('a')) mobileMenu.open = false;
});

document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && mobileMenu.open) {
    mobileMenu.open = false;
    mobileMenu.querySelector('summary').focus();
  }
});

const reviewForm = document.querySelector('#review form');
if (reviewForm) {
  const button = reviewForm.querySelector('button');
  const message = reviewForm.querySelector('[role=status]');
  const contact = reviewForm.elements.contact;
  button.disabled = false;
  reviewForm.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    const value = contact.value.trim();
    const digits = value.replace(/\D/g, '').length;
    if (!/^@[a-z0-9_]{5,32}$/i.test(value) &&
        !(/^\+?[0-9() .-]+$/.test(value) && digits >= 7 && digits <= 15)) {
      message.dataset.state = 'error';
      message.textContent = 'Укажите телефон или Telegram в формате @username.';
      contact.focus();
      return;
    }
    button.disabled = true;
    message.dataset.state = 'pending';
    message.textContent = 'Отправляем заявку…';
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 25000);
    try {
      const response = await fetch(reviewForm.action, {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify(Object.fromEntries(new FormData(reviewForm))),
        signal: controller.signal
      });
      if (!response.ok || (await response.json()).ok !== true) throw new Error();
      reviewForm.reset();
      message.dataset.state = 'success';
      message.textContent = 'Заявка принята. Свяжемся с вами и согласуем время созвона.';
      button.textContent = 'Заявка отправлена';
      window.dispatchEvent(new Event('faktops-lead-accepted'));
    } catch {
      message.dataset.state = 'error';
      message.textContent = 'Не удалось подтвердить отправку. Попробуйте позже или напишите в Telegram.';
      button.disabled = false;
    } finally {
      clearTimeout(timer);
    }
  });
}

// Keep the source on the detailed pilot request as well.
document.querySelector('#pilot-form')?.addEventListener('formdata', event => {
  const data = event.formData;
  const source = 'Страница: https://faktops.ru' + location.pathname;
  for (const [field, limit] of [['note', 600], ['scenario', 180]]) {
    const combined = [data.get(field), source].filter(Boolean).join('\n');
    if (combined.length <= limit) {
      data.set(field, combined);
      break;
    }
  }
});
