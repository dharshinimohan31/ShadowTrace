import { Component, Suspense, lazy, useEffect, useState, type ReactNode } from "react";
import { ThreatGlobeFallback } from "./ThreatGlobeFallback";

const LazyGlobeScene = lazy(() => import("./ThreatGlobeScene"));

interface ErrorBoundaryState {
  hasError: boolean;
}

class WebGLErrorBoundary extends Component<{ children: ReactNode }, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return <ThreatGlobeFallback />;
    }
    return this.props.children;
  }
}

function detectWebGLSupport(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl") || canvas.getContext("experimental-webgl"))
    );
  } catch {
    return false;
  }
}

export function ThreatGlobeCanvas() {
  const [webglSupported, setWebglSupported] = useState(false);

  useEffect(() => {
    setWebglSupported(detectWebGLSupport());
  }, []);

  if (!webglSupported) {
    return <ThreatGlobeFallback />;
  }

  return (
    <div className="w-24 h-24 relative" aria-label="Interactive 3D holographic threat globe">
      <WebGLErrorBoundary>
        <Suspense fallback={<ThreatGlobeFallback />}>
          <LazyGlobeScene />
        </Suspense>
      </WebGLErrorBoundary>
    </div>
  );
}
