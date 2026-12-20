import { useId, useState, type ComponentProps } from 'react'
import { Check, CircleAlert } from 'lucide-react'

interface InputProps extends ComponentProps<'input'> {
  label: string
  /** An error from the server. Wins over `validate`. */
  error?: string
  /** Checked once the person leaves the field, then on every keystroke. Return a message, or null when fine. */
  validate?: (value: string) => string | null
}

export function Input({ label, error, validate, id, onBlur, value, ...rest }: InputProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const errorId = `${inputId}-error`
  const [touched, setTouched] = useState(false)

  const text = typeof value === 'string' ? value : ''
  const checked = validate && touched && text !== '' ? validate(text) : null
  const message = error ?? checked ?? undefined
  const valid = validate && touched && text !== '' && !message

  return (
    <div className="field">
      <label htmlFor={inputId}>{label}</label>
      <div className="input-wrap">
        <input
          id={inputId}
          value={value}
          aria-invalid={message ? true : undefined}
          aria-describedby={message ? errorId : undefined}
          onBlur={(event) => {
            setTouched(true)
            onBlur?.(event)
          }}
          {...rest}
        />
        {valid && <Check className="icon input-ok" aria-hidden="true" />}
      </div>
      {message && (
        <p id={errorId} className="field-error">
          <CircleAlert className="icon" style={{ width: 14, height: 14 }} aria-hidden="true" />
          {message}
        </p>
      )}
    </div>
  )
}
