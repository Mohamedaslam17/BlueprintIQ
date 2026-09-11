import React, { Suspense, useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import { EffectComposer, Bloom } from '@react-three/postprocessing';
import * as THREE from 'three';

// ---------------------------------------------------------------------------
// 1. PROCESS HUD BADGE (Matching reference: ANALYZE, VALIDATE, PLAN, DELIVER)
// ---------------------------------------------------------------------------
function ProcessBadge({ label, position, color = '#00ff88' }) {
  const badgeRef = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();
    if (badgeRef.current) {
      badgeRef.current.position.y = position[1] + Math.sin(time * 1.5 + position[0]) * 0.07;
      badgeRef.current.position.x = position[0] + Math.cos(time * 1.2 + position[1]) * 0.04;
    }
  });

  return (
    <group ref={badgeRef} position={position}>
      {/* Node Anchor Point */}
      <mesh>
        <sphereGeometry args={[0.07, 16, 16]} />
        <meshBasicMaterial color={color} />
      </mesh>
      <mesh>
        <sphereGeometry args={[0.15, 16, 16]} />
        <meshBasicMaterial color={color} transparent opacity={0.3} />
      </mesh>

      {/* HTML HUD Badge */}
      <Html center distanceFactor={14} zIndexRange={[50, 0]} style={{ pointerEvents: 'none', userSelect: 'none' }}>
        <div style={{
          background: 'rgba(2, 8, 18, 0.92)',
          border: `1.5px solid ${color}`,
          boxShadow: `0 0 14px ${color}88, inset 0 0 8px ${color}33`,
          borderRadius: '4px',
          padding: '4px 14px',
          color: '#ffffff',
          fontSize: '11px',
          fontWeight: '700',
          letterSpacing: '2px',
          whiteSpace: 'nowrap',
          textShadow: `0 0 8px ${color}`,
          backdropFilter: 'blur(8px)',
          display: 'flex',
          alignItems: 'center',
          gap: '6px'
        }}>
          {label}
        </div>
      </Html>
    </group>
  );
}

// ---------------------------------------------------------------------------
// 2. MAIN 3D INTELLIGENCE CORE (Positioned Far Right, Clear of Login Card)
// ---------------------------------------------------------------------------
function IntelligenceCore({ position = [8.8, 0.1, 0] }) {
  const outerSphereRef = useRef();
  const innerCoreRef = useRef();
  const ring1Ref = useRef();
  const ring2Ref = useRef();
  const ring3Ref = useRef();
  const groupRef = useRef();

  // Geodesic vertex coordinates for luminous points
  const vertexPoints = useMemo(() => {
    const geom = new THREE.IcosahedronGeometry(2.35, 2);
    const pos = geom.attributes.position;
    const points = [];
    for (let i = 0; i < pos.count; i += 3) {
      points.push(new THREE.Vector3(pos.getX(i), pos.getY(i), pos.getZ(i)));
    }
    return points;
  }, []);

  useFrame((state) => {
    const time = state.clock.getElapsedTime();

    // Continuous smooth sphere rotation
    if (outerSphereRef.current) {
      outerSphereRef.current.rotation.y = time * 0.18;
      outerSphereRef.current.rotation.x = Math.sin(time * 0.2) * 0.08;
    }

    if (innerCoreRef.current) {
      innerCoreRef.current.rotation.y = -time * 0.28;
      innerCoreRef.current.rotation.z = Math.cos(time * 0.2) * 0.12;
    }

    // Orbiting rings smooth rotation
    if (ring1Ref.current) {
      ring1Ref.current.rotation.z = time * 0.15;
      ring1Ref.current.rotation.y = Math.sin(time * 0.12) * 0.15;
    }

    if (ring2Ref.current) {
      ring2Ref.current.rotation.z = -time * 0.2;
      ring2Ref.current.rotation.x = 0.5 + Math.cos(time * 0.14) * 0.12;
    }

    if (ring3Ref.current) {
      ring3Ref.current.rotation.y = time * 0.22;
      ring3Ref.current.rotation.z = -0.4 + Math.sin(time * 0.1) * 0.1;
    }

    // Subtle breathing floating motion
    if (groupRef.current) {
      groupRef.current.position.y = position[1] + Math.sin(time * 0.9) * 0.1;
    }
  });

  return (
    <group ref={groupRef} position={position}>
      {/* Central Core Point Lights */}
      <pointLight color="#00f0ff" intensity={4.5} distance={22} decay={2} />
      <pointLight color="#00ff88" intensity={2.5} distance={16} decay={2} position={[0, 1, 1]} />

      {/* Primary Outer Geodesic Wireframe Sphere */}
      <mesh ref={outerSphereRef}>
        <icosahedronGeometry args={[2.3, 2]} />
        <meshStandardMaterial
          color="#00f0ff"
          emissive="#0088cc"
          emissiveIntensity={0.8}
          wireframe
          transparent
          opacity={0.65}
          roughness={0.2}
          metalness={0.8}
        />
      </mesh>

      {/* Luminous Node Points on Vertices */}
      <points>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={vertexPoints.length}
            array={new Float32Array(vertexPoints.flatMap(v => [v.x, v.y, v.z]))}
            itemSize={3}
          />
        </bufferGeometry>
        <pointsMaterial size={0.085} color="#00ffcc" transparent opacity={0.92} sizeAttenuation />
      </points>

      {/* Inner Glowing Core */}
      <mesh ref={innerCoreRef} scale={[0.65, 0.65, 0.65]}>
        <icosahedronGeometry args={[1.9, 1]} />
        <meshPhysicalMaterial
          color="#0055ff"
          emissive="#00f0ff"
          emissiveIntensity={0.45}
          roughness={0.1}
          metalness={0.1}
          transmission={0.85}
          transparent
          opacity={0.6}
          wireframe
        />
      </mesh>

      {/* Innermost Plasma Core */}
      <mesh scale={[0.35, 0.35, 0.35]}>
        <dodecahedronGeometry args={[1.4, 0]} />
        <meshBasicMaterial color="#00ff88" wireframe transparent opacity={0.75} />
      </mesh>

      {/* Orbital Ring 1 - Emerald Green */}
      <group ref={ring1Ref} rotation={[0.55, 0.2, -0.4]}>
        <mesh>
          <torusGeometry args={[3.3, 0.022, 16, 120]} />
          <meshBasicMaterial color="#00ff88" transparent opacity={0.75} />
        </mesh>
        <mesh>
          <torusGeometry args={[3.3, 0.055, 16, 120]} />
          <meshBasicMaterial color="#00ff88" transparent opacity={0.18} />
        </mesh>
      </group>

      {/* Orbital Ring 2 - High Tilt Cyan */}
      <group ref={ring2Ref} rotation={[-0.65, 0.4, 0.5]}>
        <mesh>
          <torusGeometry args={[3.65, 0.022, 16, 120]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.7} />
        </mesh>
        <mesh>
          <torusGeometry args={[3.65, 0.055, 16, 120]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.15} />
        </mesh>
      </group>

      {/* Orbital Ring 3 - Deep Neon Teal */}
      <group ref={ring3Ref} rotation={[0.2, -0.7, 0.8]}>
        <mesh>
          <torusGeometry args={[3.0, 0.018, 16, 100]} />
          <meshBasicMaterial color="#0088ff" transparent opacity={0.55} />
        </mesh>
      </group>

      {/* 4 Process Badges - Positioned Cleanly Around the Right Sphere */}
      <ProcessBadge label="ANALYZE" position={[-1.8, 2.3, 0.9]} color="#00ff88" />
      <ProcessBadge label="PLAN" position={[-2.2, -0.3, 1.2]} color="#00ff88" />
      <ProcessBadge label="VALIDATE" position={[2.3, 1.6, 0.7]} color="#00ff88" />
      <ProcessBadge label="DELIVER" position={[2.1, -1.4, 0.9]} color="#00ff88" />
    </group>
  );
}

// ---------------------------------------------------------------------------
// 3. AMBIENT PARTICLES FIELD
// ---------------------------------------------------------------------------
function ParticleField({ count = 220 }) {
  const pointsRef = useRef();

  const [positions, colors] = useMemo(() => {
    const pos = new Float32Array(count * 3);
    const col = new Float32Array(count * 3);
    const cyan = new THREE.Color('#00f0ff');
    const green = new THREE.Color('#00ff88');
    const blue = new THREE.Color('#0055aa');

    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 40 + 3;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 20;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 25;

      const rand = Math.random();
      const chosenColor = rand < 0.5 ? cyan : rand < 0.8 ? green : blue;
      col[i * 3] = chosenColor.r;
      col[i * 3 + 1] = chosenColor.g;
      col[i * 3 + 2] = chosenColor.b;
    }
    return [pos, col];
  }, [count]);

  useFrame((state) => {
    if (pointsRef.current) {
      pointsRef.current.rotation.y = state.clock.getElapsedTime() * 0.02;
    }
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={count} array={positions} itemSize={3} />
        <bufferAttribute attach="attributes-color" count={count} array={colors} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial size={0.06} vertexColors transparent opacity={0.65} sizeAttenuation />
    </points>
  );
}

// ---------------------------------------------------------------------------
// 4. 3D PERSPECTIVE WIREFRAME GRID FLOOR
// ---------------------------------------------------------------------------
function GridFloor() {
  return (
    <group position={[0, -3.2, 0]}>
      {/* Primary Cyan Grid */}
      <gridHelper args={[95, 95, '#00f0ff', '#0a223f']} position={[2, 0, 0]} />
      
      {/* Ground Floor Plane */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[2, -0.05, 0]}>
        <planeGeometry args={[95, 95]} />
        <meshBasicMaterial color="#020814" transparent opacity={0.85} />
      </mesh>
    </group>
  );
}

// ---------------------------------------------------------------------------
// 5. MOUSE PARALLAX CONTROLLER
// ---------------------------------------------------------------------------
function MouseParallax() {
  useFrame((state) => {
    const targetX = 2.0 + state.pointer.x * 0.5;
    const targetY = 0.5 + state.pointer.y * 0.35;

    state.camera.position.x += (targetX - state.camera.position.x) * 0.025;
    state.camera.position.y += (targetY - state.camera.position.y) * 0.025;
    state.camera.lookAt(2.6, 0.1, 0);
  });
  return null;
}

// ---------------------------------------------------------------------------
// 6. EXPORTED LOGIN 3D SCENE
// ---------------------------------------------------------------------------
export default function LoginScene() {
  return (
    <Canvas
      camera={{ position: [2.0, 0.5, 15], fov: 42 }}
      style={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        zIndex: 1,
        pointerEvents: 'none'
      }}
      gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
    >
      <color attach="background" args={['#000000']} />
      <fog attach="fog" args={['#000000', 12, 40]} />

      {/* Lighting */}
      <ambientLight intensity={0.45} />
      <directionalLight position={[12, 15, 10]} intensity={0.9} color="#00f0ff" />
      <directionalLight position={[-10, -5, -5]} intensity={0.4} color="#00ff88" />

      <Suspense fallback={null}>
        <MouseParallax />

        {/* 3D Perspective Grid Floor */}
        <GridFloor />

        {/* Floating Intelligence Core with Orbital Rings & Process Badges (Shifted to Far Right) */}
        <IntelligenceCore position={[8.8, 0.1, 0]} />

        {/* Ambient Floating Particles */}
        <ParticleField count={220} />

        {/* Bloom Post Processing */}
        <EffectComposer disableNormalPass>
          <Bloom
            luminanceThreshold={0.25}
            luminanceSmoothing={0.85}
            height={300}
            intensity={1.25}
            opacity={1.0}
          />
        </EffectComposer>
      </Suspense>
    </Canvas>
  );
}
