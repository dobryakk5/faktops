'use strict';

const form = document.querySelector('#ai-calculator');
const field = name => form.elements.namedItem(name);
const display = (id, value) => { document.getElementById(id).textContent = value; };
const number = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 1 });
const count = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 });
const rubles = new Intl.NumberFormat('ru-RU', {
  style: 'currency', currency: 'RUB', maximumFractionDigits: 0,
});
const weeksPerMonth = 52 / 12;
const daysPerMonth = weeksPerMonth * 7;

const presets = {
  jewelry: { weekly: 80, missed: 16, conversion: 15, ticket: 18000, margin: 40 },
  dental: { weekly: 110, missed: 22, conversion: 24, ticket: 9000, margin: 50 },
  repair: { weekly: 70, missed: 14, conversion: 25, ticket: 12000, margin: 35 },
  school: { weekly: 160, missed: 32, conversion: 10, ticket: 25000, margin: 45 },
  coffee: { weekly: 60, missed: 9, conversion: 20, ticket: 500, margin: 30 },
};
const businessFields = ['weekly', 'missed', 'conversion', 'ticket', 'margin', 'recovery', 'monthly'];
const costRegion = document.querySelector('#cost-title').closest('section');
const costFields = [...costRegion.querySelectorAll('input')];
const hoursFields = costFields.filter(input => input.hasAttribute('data-hours'));
const resultFields = ['upfront', 'lost', 'contribution', 'net', 'daily-target', 'daily-current'];

const value = name => field(name).valueAsNumber;
const fraction = name => value(name) / 100;

function validate(fields) {
  let firstInvalid;
  for (const input of fields) {
    input.setAttribute('aria-invalid', String(!input.validity.valid));
    if (!input.validity.valid && !firstInvalid) firstInvalid = input;
  }
  return firstInvalid;
}

function report(id, invalid, message) {
  display(id, invalid ? message : '');
  document.getElementById(id).hidden = !invalid;
}

function calculate() {
  const weekly = value('weekly');
  const missed = value('missed');
  field('missed').max = field('weekly').validity.valid ? weekly : 10000000;
  const badBusiness = validate(businessFields.map(field));
  const badCost = validate(costFields);
  report('calc-error', badBusiness, field('missed').validity.rangeOverflow
    ? 'Число обращений без ответа не может превышать общее число обращений за неделю.'
    : 'Заполните все поля допустимыми числами. Доли и проценты — от 0 до 100.');
  report('cost-error', badCost, 'Проверьте значения в смете. Обязательные поля должны содержать неотрицательные числа.');

  const quote = value('quote');
  const hasQuote = field('quote').value !== '' && field('quote').validity.valid;
  const hours = hoursFields.reduce((total, input) => total + input.valueAsNumber, 0);
  const estimated = (hours * value('rate') + value('extras')) * (1 + fraction('reserve'));
  const upfront = hasQuote ? quote : estimated;
  const invalidUpfront = !hasQuote && badCost;
  display('cost-summary', badCost
    ? ''
    : `Расчёт по работам: ${number.format(hours)} ч · ${rubles.format(estimated)}${hasQuote ? ' · Для окупаемости используется готовая смета.' : ''}`);

  if (badBusiness || invalidUpfront) {
    display('payback', 'Проверьте исходные данные');
    resultFields.forEach(id => display(id, '—'));
    display('target-note', '');
    return;
  }

  const lost = missed * weeksPerMonth;
  const contributionPerMissed = fraction('recovery') * fraction('conversion') * value('ticket') * fraction('margin');
  const contribution = lost * contributionPerMissed;
  const net = contribution - value('monthly');
  const requiredPerMonth = upfront / 12 + value('monthly');
  const contributionPerInquiry = weekly > 0 ? (missed / weekly) * contributionPerMissed : 0;
  const months = upfront / net;
  let payback = 'При этих данных не окупается';
  if (net > 0) {
    payback = upfront === 0 ? 'Положительный эффект с первого месяца'
      : months < 0.1 ? 'Менее 0,1 месяца' : `Окупаемость: ${number.format(months)} мес.`;
  }
  const dailyTarget = requiredPerMonth === 0 ? '0'
    : contributionPerInquiry > 0 ? count.format(Math.ceil(requiredPerMonth / contributionPerInquiry / daysPerMonth)) : '—';

  display('payback', payback);
  display('upfront', rubles.format(upfront));
  display('lost', count.format(lost));
  display('contribution', rubles.format(contribution));
  display('net', rubles.format(net));
  display('daily-target', dailyTarget);
  display('daily-current', number.format(weekly / 7));
  display('target-note', dailyTarget === '—'
    ? 'При заданных долях и марже расчёт не даёт целевого объёма.'
    : 'При той же доле пропущенных обращений и той же экономике сделки.');
}

field('preset').addEventListener('change', () => {
  const preset = presets[field('preset').value];
  if (preset) {
    for (const [name, amount] of Object.entries(preset)) field(name).value = amount;
  }
  calculate();
});
form.addEventListener('input', ({ target }) => {
  if (target.name === 'preset') return;
  if (['weekly', 'missed', 'conversion', 'ticket', 'margin'].includes(target.name)) field('preset').value = 'custom';
  calculate();
});
form.addEventListener('submit', event => event.preventDefault());
calculate();
form.hidden = false;
