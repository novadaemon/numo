import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

import { CURRENCY_CONFIG } from '@/config'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Format a Date as YYYY-MM-DD using the local timezone.
 * Avoids toISOString(), which converts to UTC and can shift the day.
 */
export function toLocalDateString(date: Date = new Date()): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

/**
 * Formato de fecha: DD/MM/YYYY (es-ES)
 *
 * IMPORTANTE: Parsear manualmente para evitar problemas de zona horaria.
 * new Date("2026-04-29") en UTC-3 sería "2026-04-28" porque asume UTC.
 * Solución: crear Date desde componentes de año/mes/día
 */
export function formatDate(dateString: string): string {
  // Parsear "2026-04-29" a componentes
  const [year, month, day] = dateString.split('-').map(Number)
  // Crear Date con zona horaria local (no UTC)
  const date = new Date(year, month - 1, day)
  return date.toLocaleDateString('es-ES', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  })
}

function createCurrencyFormatter(currency: string): Intl.NumberFormat {
  return new Intl.NumberFormat(CURRENCY_CONFIG.locale, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

function getCurrencyFormatter(): Intl.NumberFormat {
  try {
    return createCurrencyFormatter(CURRENCY_CONFIG.code)
  } catch {
    console.warn(
      `Invalid VITE_CURRENCY "${CURRENCY_CONFIG.code}", falling back to UYU`
    )
    return createCurrencyFormatter('UYU')
  }
}

const currencyFormatter = getCurrencyFormatter()

/**
 * Formato de moneda con 2 decimales.
 * La moneda se configura con VITE_CURRENCY en el .env (default: UYU)
 */
export function formatCurrency(amount: number): string {
  return currencyFormatter.format(amount)
}
