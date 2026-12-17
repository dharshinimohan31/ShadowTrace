import { useEffect, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import type { Group } from "three";

function GlobeMesh({ reducedMotion }: { reducedMotion: boolean }) {
  const groupRef = useRef<Group>(null);

  useFrame((_state, delta) => {
    if (!reducedMotion && groupRef.current) {
      groupRef.current.rotation.y += delta * 0.45;
      groupRef.current.rotation.x = 0.25;
    }
  });

  return (
    <group ref={groupRef}>
      <mesh>
        <icosahedronGeometry args={[1.15, 2]} />
        <meshBasicMaterial color="#FF1685" wireframe transparent opacity={0.65} />
      </mesh>
      <mesh rotation={[Math.PI / 2.6, 0.3, 0]}>
        <torusGeometry args={[1.5, 0.022, 8, 48]} />
        <meshBasicMaterial color="#FF5EB5" transparent opacity={0.85} />
      </mesh>
      <mesh position={[0.85, 0.52, 0.55]}>
        <sphereGeometry args={[0.075, 10, 10]} />
        <meshBasicMaterial color="#22D3EE" />
      </mesh>
      <mesh position={[-0.75, -0.4, 0.72]}>
        <sphereGeometry args={[0.085, 10, 10]} />
        <meshBasicMaterial color="#8A43FF" />
      </mesh>
      <mesh position={[0.2, -0.82, -0.7]}>
        <sphereGeometry args={[0.075, 10, 10]} />
        <meshBasicMaterial color="#FF5EB5" />
      </mesh>
    </group>
  );
}

export default function ThreatGlobeScene() {
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(mq.matches);
    const handler = (event: MediaQueryListEvent) => setReducedMotion(event.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{ position: [0, 0, 3.8], fov: 42 }}
      gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}
    >
      <ambientLight intensity={0.7} />
      <GlobeMesh reducedMotion={reducedMotion} />
    </Canvas>
  );
}
