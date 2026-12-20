import { useRef } from 'react'
import { Moon, Sun } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { IconSwap } from '@/components/ui/IconSwap'
import { useTheme } from '@/hooks/useTheme'

export function ThemeToggle() {
  const { theme, toggle } = useTheme()
  const ref = useRef<HTMLButtonElement>(null)
  return (
    <Button
      ref={ref}
      variant="ghost"
      className="btn-icon"
      aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      onClick={() => void toggle(ref.current)}
    >
      <IconSwap first={<Sun className="icon" />} second={<Moon className="icon" />} showSecond={theme === 'dark'} />
    </Button>
  )
}
