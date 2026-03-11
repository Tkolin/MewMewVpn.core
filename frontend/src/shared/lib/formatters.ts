export function formatMoney(amount: number): string {
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount)
}

export function formatMoneyShort(amount: number): string {
  return `${new Intl.NumberFormat('ru-RU').format(amount)} ₽`
}

export function formatDate(date: string | Date): string {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(date))
}

export function pluralize(n: number, one: string, few: string, many: string): string {
  const abs = Math.abs(n) % 100
  const lastDigit = abs % 10
  if (abs > 10 && abs < 20) return many
  if (lastDigit > 1 && lastDigit < 5) return few
  if (lastDigit === 1) return one
  return many
}

export function daysText(n: number): string {
  return `${n} ${pluralize(n, 'день', 'дня', 'дней')}`
}

export function devicesText(n: number): string {
  return `${n} ${pluralize(n, 'устройство', 'устройства', 'устройств')}`
}
