import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getNotifications, type NotificationRecord } from '../api/notificationClient'

const TYPE_STYLE: Record<string, string> = {
  QUARANTINE_ALERT: 'bg-red-100 text-red-800',
  MANUAL_REVIEW_REQUIRED: 'bg-amber-100 text-amber-800',
}

const TYPE_LABEL: Record<string, string> = {
  QUARANTINE_ALERT: 'Bloqueio confirmado',
  MANUAL_REVIEW_REQUIRED: 'Revisão manual necessária',
}

export function NotificationsPage() {
  const [notifications, setNotifications] = useState<NotificationRecord[]>([])
  const [isInitialLoad, setIsInitialLoad] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    getNotifications()
      .then((data) => {
        setNotifications([...data].reverse())
        setError(null)
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'erro desconhecido'))
      .finally(() => setIsInitialLoad(false))
  }, [])

  useEffect(() => {
    load()
    const interval = setInterval(load, 5000)
    return () => clearInterval(interval)
  }, [load])

  return (
    <div className="mx-auto max-w-4xl p-6">
      <h1 className="text-2xl font-semibold text-gray-900">Notificações</h1>
      <p className="mt-1 text-sm text-gray-500">
        Alertas enviados pelo <code>notification-service</code> — acionados pelo Quarantine
        service ao fim de cada SAGA (sucesso ou compensação). Atualiza a cada 5s.
      </p>

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}

      {isInitialLoad ? (
        <p className="mt-4 text-sm text-gray-500">Carregando...</p>
      ) : notifications.length === 0 ? (
        <p className="mt-4 text-sm text-gray-500">Nenhuma notificação enviada ainda.</p>
      ) : (
        <ul className="mt-4 space-y-2">
          {notifications.map((notification) => (
            <li
              key={notification.notification_id}
              className="rounded-md border border-gray-200 bg-white p-3"
            >
              <div className="flex items-center justify-between">
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                    TYPE_STYLE[notification.type] ?? 'bg-gray-100 text-gray-800'
                  }`}
                >
                  {TYPE_LABEL[notification.type] ?? notification.type}
                </span>
                <span className="text-xs text-gray-400">
                  {new Date(notification.received_at).toLocaleString()}
                </span>
              </div>
              <p className="mt-2 text-sm text-gray-900">{notification.message}</p>
              <p className="mt-1 text-xs text-gray-500">
                jogador <span className="font-medium">{notification.player_id}</span> ·{' '}
                <Link to={`/cases/${notification.case_id}`} className="text-indigo-600 hover:underline">
                  ver caso
                </Link>
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
