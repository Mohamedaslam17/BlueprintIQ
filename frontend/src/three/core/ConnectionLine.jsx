import React from 'react';
import { QuadraticBezierLine } from '@react-three/drei';

export default function ConnectionLine({ start, end, color = '#ffaa00', dashed = false, isCompleted = false }) {
  const mid = [
    (start[0] + end[0]) / 2,
    (start[1] + end[1]) / 2 + 1.5, // arch upwards 
    (start[2] + end[2]) / 2
  ];

  return (
    <>
      <QuadraticBezierLine
        start={start}
        end={end}
        mid={mid}
        color={color}
        lineWidth={dashed ? 1 : 2}
        dashed={dashed}
        dashScale={dashed ? 50 : 0}
        dashSize={1}
        dashOffset={0}
        transparent
        opacity={dashed ? 0.3 : 0.8}
        toneMapped={false}
      />
      
      {/* Outer glow line if completed */}
      {isCompleted && (
        <QuadraticBezierLine
          start={start}
          end={end}
          mid={mid}
          color={color}
          lineWidth={6}
          transparent
          opacity={0.2}
          toneMapped={false}
        />
      )}
    </>
  );
}
