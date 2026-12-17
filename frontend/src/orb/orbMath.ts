export function fibonacciSphere(count: number): Float32Array {
  const points = new Float32Array(count * 3);
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < count; i++) {
    const y = 1 - (i / Math.max(1, count - 1)) * 2;
    const radius = Math.sqrt(Math.max(0, 1 - y * y));
    const angle = goldenAngle * i;
    const offset = i * 3;
    points[offset] = Math.cos(angle) * radius;
    points[offset + 1] = y;
    points[offset + 2] = Math.sin(angle) * radius;
  }
  return points;
}
