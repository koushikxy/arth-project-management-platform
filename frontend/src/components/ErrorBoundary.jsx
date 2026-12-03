import { Component } from 'react'

export default class ErrorBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="grid min-h-dvh place-items-center p-6 text-center">
        <div>
          <h1 className="text-xl font-semibold">This page hit a problem</h1>
          <p className="mt-2 text-muted">Reload to try again. Your saved work is safe.</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-5 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white"
          >
            Reload
          </button>
        </div>
      </div>
    )
  }
}
