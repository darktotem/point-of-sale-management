import { useEffect, useEffectEvent } from 'react'

const MAX_GAP_MS = 60 // keys from a scanner arrive far faster than a person types
const MIN_LENGTH = 4

/**
 * Listens for USB/Bluetooth barcode scanners, which "type" the code quickly and press Enter.
 * Calls onScan(code) once per scan. Slow human typing is ignored.
 */
export function useBarcodeScanner(onScan: (code: string) => void, enabled = true) {
  const handleScan = useEffectEvent(onScan)

  useEffect(() => {
    if (!enabled) return

    let buffer = ''
    let lastKeyAt = 0

    function onKeyDown(event: KeyboardEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey) return

      if (event.timeStamp - lastKeyAt > MAX_GAP_MS) buffer = ''
      lastKeyAt = event.timeStamp

      if (event.key === 'Enter') {
        if (buffer.length >= MIN_LENGTH) handleScan(buffer)
        buffer = ''
      } else if (event.key.length === 1) {
        buffer += event.key
      }
    }

    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [enabled])
}
