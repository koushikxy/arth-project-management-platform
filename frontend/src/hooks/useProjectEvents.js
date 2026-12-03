import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { getAccessToken, refreshSession } from '../api/client'

const KEYS = ['tasks', 'task', 'project', 'projects', 'dashboard', 'activity']

function socketUrl() {
  const base = import.meta.env.VITE_API_BASE_URL || '/api'
  const url = new URL(`${base}/ws`, window.location.origin)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  return url.toString()
}

export function useProjectEvents(projectId, onEvent) {
  const queryClient = useQueryClient()
  const [live, setLive] = useState(false)

  useEffect(() => {
    if (!projectId) return
    let socket
    let retry
    let attempts = 0
    let stopped = false

    const connect = () => {
      socket = new WebSocket(socketUrl())
      socket.onopen = () => {
        socket.send(JSON.stringify({ token: getAccessToken(), project_id: projectId }))
      }
      socket.onmessage = (message) => {
        const event = JSON.parse(message.data)
        if (event.type === 'ready') {
          attempts = 0
          setLive(true)
          return
        }
        KEYS.forEach((key) => queryClient.invalidateQueries({ queryKey: [key] }))
        onEvent?.(event)
      }
      socket.onclose = async (closed) => {
        setLive(false)
        if (stopped || closed.code === 4403) return
        if (closed.code === 4401) await refreshSession().catch(() => {})
        attempts += 1
        retry = setTimeout(connect, Math.min(30000, 1000 * 2 ** attempts))
      }
    }

    connect()
    return () => {
      stopped = true
      clearTimeout(retry)
      socket?.close()
    }
  }, [projectId, queryClient, onEvent])

  return live
}
