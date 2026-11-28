"use client";
import { useEffect, useRef } from "react";
import * as THREE from "three";
export default function ShieldScene() {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = host.current;
    if (!el) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.6));
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene(),
      camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
    camera.position.z = 10;
    const group = new THREE.Group();
    scene.add(group);
    const shape = new THREE.Shape();
    shape.moveTo(0, 1.9);
    shape.lineTo(1.55, 1.3);
    shape.lineTo(1.48, -0.25);
    shape.quadraticCurveTo(1.32, -1.25, 0, -1.98);
    shape.quadraticCurveTo(-1.32, -1.25, -1.48, -0.25);
    shape.lineTo(-1.55, 1.3);
    shape.closePath();
    const geo = new THREE.ExtrudeGeometry(shape, {
      depth: 0.37,
      bevelThickness: 0.1,
      bevelSize: 0.09,
      bevelSegments: 3,
      steps: 1,
    });
    const shield = new THREE.Mesh(
      geo,
      new THREE.MeshPhysicalMaterial({
        color: 0x145968,
        metalness: 0.64,
        roughness: 0.23,
        clearcoat: 0.95,
      }),
    );
    group.add(shield);
    const outline = new THREE.LineSegments(
      new THREE.EdgesGeometry(geo, 25),
      new THREE.LineBasicMaterial({ color: 0x91fff0 }),
    );
    group.add(outline);
    const check = new THREE.CatmullRomCurve3(
      [
        new THREE.Vector3(-0.72, 0, 0.54),
        new THREE.Vector3(-0.19, -0.45, 0.54),
        new THREE.Vector3(0.76, 0.59, 0.54),
      ],
      false,
      "centripetal",
    );
    group.add(
      new THREE.Mesh(
        new THREE.TubeGeometry(check, 30, 0.084, 10, false),
        new THREE.MeshStandardMaterial({
          color: 0xb5fff1,
          emissive: 0x34ac99,
          emissiveIntensity: 0.65,
        }),
      ),
    );
    for (let i = 0; i < 3; i++) {
      const ring = new THREE.Mesh(
        new THREE.TorusGeometry(2.3 + i * 0.43, 0.009, 5, 110),
        new THREE.MeshBasicMaterial({
          color: i === 1 ? 0x61c9ae : 0x336d64,
          transparent: true,
          opacity: 0.6,
        }),
      );
      ring.rotation.set(1.05, 0.2, i * 0.45);
      scene.add(ring);
    }
    scene.add(new THREE.AmbientLight(0xa8e7fe, 2));
    const light = new THREE.DirectionalLight(0xaffff1, 6);
    light.position.set(-2, 3, 5);
    scene.add(light);
    const resize = new ResizeObserver(() => {
      const w = el.clientWidth,
        h = el.clientHeight;
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    });
    resize.observe(el);
    const low = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    function loop(t: number) {
      group.rotation.y = low ? -0.3 : -0.35 + Math.sin(t / 2400) * 0.22;
      group.rotation.z = -0.08;
      group.position.y = low ? 0 : Math.sin(t / 1650) * 0.11;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    el.classList.add("rendered");
    return () => {
      cancelAnimationFrame(raf);
      resize.disconnect();
      scene.traverse((o) => {
        if (o instanceof THREE.Mesh || o instanceof THREE.LineSegments) {
          o.geometry.dispose();
          o.material.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
      el.classList.remove("rendered");
    };
  }, []);
  return (
    <div
      className="shieldscene"
      ref={host}
      aria-label="Three-dimensional security shield"
    >
      <span>✓</span>
    </div>
  );
}
