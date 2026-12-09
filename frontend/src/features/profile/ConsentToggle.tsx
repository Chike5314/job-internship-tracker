import { useState } from 'react'
import { useUpdateConsents } from './useProfile'

interface ConsentToggleProps {
  field: 'discoverable' | 'representedByPartner' | 'aiScoring'
  defaultValue: boolean
  onChange?: (value: boolean) => void
  label: string
  description: string
}

export function ConsentToggle({ field, defaultValue, onChange, label, description }: ConsentToggleProps) {
  const mutation = useUpdateConsents()
  const [localValue, setLocalValue] = useState(defaultValue)

  return (
    <div style={{ marginBottom: 'var(--space-3)' }}>
      <label className="t-body-sm" style={{ fontWeight: 500, marginBottom: 'var(--space-1)' }}>
        {label}
        <input
          type="checkbox"
          checked={localValue}
          onChange={async (e: React.ChangeEvent<HTMLInputElement>) => {
            const value = e.target.checked
            setLocalValue(value)
            try {
              await mutation.mutateAsync({ [field]: value })
              onChange?.(value)
            } catch {
              setLocalValue(!value)
            }
          }}
          disabled={mutation.isPending}
        />
      </label>
      <p className="t-caption" style={{ color: 'var(--color-text-subtle)', margin: '0' }}>
        {description}
      </p>
    </div>
  )
}
