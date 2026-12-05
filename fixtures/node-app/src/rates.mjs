// Exchange rates, fetched in the background when the module starts.
let rates = null;

export function loadRates() {
  const delay = [5, 5, 120][Math.floor(Math.random() * 3)]; // the rates service is sometimes slow
  setTimeout(() => { rates = { EUR: 100, PLN: 23 }; }, delay);
}

export function rate(code) {
  return rates ? rates[code] : undefined;
}
