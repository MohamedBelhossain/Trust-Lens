import { Component } from "react";

/**
 * A crashed page should offer a way back instead of a blank screen.
 * React unmounts the tree on an uncaught render error, so this boundary keeps
 * the failure readable and reloadable.
 */
export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    // Kept in the console for the developer; never shown raw to the visitor.
    console.error("TRUSTLENS render error", error, info?.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="grid min-h-[60vh] place-items-center bg-[#05080d] px-6 text-center text-slate-300">
        <div className="max-w-md">
          <h1 className="text-xl font-semibold text-white">This page could not be shown</h1>
          <p className="mt-3 text-sm leading-6 text-slate-400">
            Something in this view failed to render. Your saved reports are untouched.
          </p>
          <div className="mt-5 flex justify-center gap-3">
            <button onClick={() => window.location.reload()} className="rounded-xl bg-[#f49a66] px-4 py-2.5 text-sm font-semibold text-[#21130e]">Reload</button>
            <a href="/dashboard" className="rounded-xl border border-white/15 px-4 py-2.5 text-sm font-medium text-slate-200">Back to the dashboard</a>
          </div>
        </div>
      </div>
    );
  }
}
