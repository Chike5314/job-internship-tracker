import { useQuery, useMutation } from '@tanstack/react-query'
import { getSuggestions, acceptSuggestions } from '@/api/profile'
import { useAuth } from '@/auth/AuthProvider'
import { useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/queryKeys'

interface Props {
  cvId: string
  onClose: () => void
}

export function SuggestionsReview({ cvId, onClose }: Props) {
  const { status } = useAuth()
  const queryClient = useQueryClient()

  const { data, isLoading, isError } = useQuery({
    queryKey: ['cv-suggestions', cvId],
    queryFn: () => getSuggestions(cvId),
    enabled: status === 'signedIn',
    staleTime: 5 * 60_000,
  })

  const acceptMutation = useMutation({
    mutationFn: ({ accepted }: { accepted: { field: string; value: string }[] }) => acceptSuggestions({ cvId, accepted }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cv-suggestions', cvId] })
      queryClient.invalidateQueries({ queryKey: queryKeys.profile.me() })
      onClose()
    },
    onError: () => {
      // errors handled by toast in upload flow
    },
  })

  if (!data || isLoading) {
    return null
  }

  if (isError) {
    return null
  }

  const pending = data.suggestions.filter((s) => !s.accepted)

  return (
    <div className="glass-dense" style={{ padding: 'var(--space-5)', maxHeight: '80vh', overflowY: 'auto' }}>
      <h3 className="t-heading-sm" style={{ marginTop: 0 }}>
        Profile suggestions from your CV
      </h3>

      <p className="t-caption" style={{ color: 'var(--color-text-subtle)' }}>
        Accept or dismiss individual items. Accepted fields will be written to
        your profile without overwriting other details.
      </p>

      {pending.length === 0 && (
        <p style={{ marginBottom: 'var(--space-4)' }}>
          All parsed items have already been accepted.
        </p>
      )}

      {pending.map((suggestion) => (
        <div
          key={suggestion.suggestedValue}
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: 'var(--space-1)',
            marginBottom: 'var(--space-3)',
            padding: 'var(--space-2)',
            borderRadius: 'var(--radius-md)',
          }}
        >
          <p className="t-body-sm" style={{ margin: 0, fontWeight: 500 }}>
            {suggestion.field === 'skills'
              ? 'Skill'
              : suggestion.field === 'phone'
              ? 'Phone'
              : 'Full name'}
          </p>

          <p className="t-caption" style={{ margin: 0, color: 'var(--color-text-subtle)' }}>
            {suggestion.suggestedValue}
          </p>

          <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
            <button
              type="button"
              onClick={() => acceptMutation.mutate({ accepted: [{ field: suggestion.field, value: suggestion.suggestedValue }] })}
              disabled={acceptMutation.isPending}
            >
              Accept
            </button>
            <button type="button" onClick={() => {}}>
              Dismiss
            </button>
          </div>
        </div>
      ))}

      {pending.length > 0 && acceptMutation.isPending && (
        <p style={{ marginTop: 'var(--space-3)' }}>
          Saving…
        </p>
      )}
    </div>
  )
}
