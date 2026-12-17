"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

export default function Twin({ health }: { health: number }) {
  const host = useRef<HTMLDivElement>(null);
  const healthRef = useRef(health);
  const [available, setAvailable] = useState(true);

  useEffect(() => {
    healthRef.current = health;
  }, [health]);

  useEffect(() => {
    const container = host.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;

    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true
      });
    } catch {
      setAvailable(false);
      return;
    }

    renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, 2)
    );

    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();

    const camera = new THREE.PerspectiveCamera(
      40,
      1,
      0.1,
      100
    );

    camera.position.set(7, 4, 6);

    const controls = new OrbitControls(
      camera,
      renderer.domElement
    );

    controls.enableDamping = true;
    controls.enablePan = false;
    controls.minDistance = 4;
    controls.maxDistance = 16;
    controls.target.set(0, 0, 0);
    controls.update();

    scene.add(
      new THREE.HemisphereLight(
        0xcceeff,
        0x142331,
        2.5
      )
    );

    const light = new THREE.DirectionalLight(
      0xffffff,
      3
    );

    light.position.set(5, 8, 6);
    scene.add(light);

    const rimLight = new THREE.DirectionalLight(
      0x42dccc,
      2
    );

    rimLight.position.set(-5, 2, -4);
    scene.add(rimLight);

    const engine = new THREE.Group();
    scene.add(engine);

    const steel = new THREE.MeshStandardMaterial({
      color: 0x718b9c,
      metalness: 0.8,
      roughness: 0.3
    });

    const darkSteel = new THREE.MeshStandardMaterial({
      color: 0x283b49,
      metalness: 0.7,
      roughness: 0.4
    });

    const activeMaterial = new THREE.MeshStandardMaterial({
      color: 0x45e0b8,
      metalness: 0.5,
      roughness: 0.3,
      emissive: 0x45e0b8,
      emissiveIntensity: 0.12
    });

    const shellMaterial = new THREE.MeshStandardMaterial({
      color: 0x34566c,
      transparent: true,
      opacity: 0.22,
      metalness: 0.4,
      roughness: 0.4,
      side: THREE.DoubleSide,
      depthWrite: false
    });

    function cylinder(
      radiusA: number,
      radiusB: number,
      length: number,
      position: number,
      material: THREE.Material
    ) {
      const mesh = new THREE.Mesh(
        new THREE.CylinderGeometry(
          radiusA,
          radiusB,
          length,
          64
        ),
        material
      );

      mesh.rotation.z = Math.PI / 2;
      mesh.position.x = position;

      engine.add(mesh);
      return mesh;
    }

    function ring(
      radius: number,
      position: number,
      material: THREE.Material
    ) {
      const mesh = new THREE.Mesh(
        new THREE.TorusGeometry(radius, 0.055, 16, 64),
        material
      );

      mesh.rotation.y = Math.PI / 2;
      mesh.position.x = position;

      engine.add(mesh);
    }

    // Central engine shaft.
    cylinder(0.18, 0.18, 5.3, 0, steel);

    // Conceptual inner engine sections.
    cylinder(0.45, 0.65, 1.8, 0.2, darkSteel);
    cylinder(0.68, 0.44, 1.0, -1.25, darkSteel);
    cylinder(0.42, 0.7, 0.8, -2.25, steel);

    // Transparent outer casing.
    const casing = new THREE.Mesh(
      new THREE.CylinderGeometry(
        1.25,
        1.25,
        5,
        64,
        1,
        true
      ),
      shellMaterial
    );

    casing.rotation.z = Math.PI / 2;
    engine.add(casing);

    ring(1.25, 2.5, steel);
    ring(1.25, 1.7, steel);
    ring(1.10, 0.6, steel);
    ring(1.10, -0.65, steel);
    ring(0.95, -2.45, steel);

    const rotors: THREE.Group[] = [];

    function rotor(
      position: number,
      radius: number,
      bladeCount: number
    ) {

      const group = new THREE.Group();
      group.position.x = position;

      const hub = new THREE.Mesh(
        new THREE.SphereGeometry(0.25, 24, 16),
        steel
      );

      group.add(hub);

      for (let i = 0; i < bladeCount; i++) {

        const pivot = new THREE.Group();

        pivot.rotation.x =
          (i / bladeCount) * Math.PI * 2;

        const blade = new THREE.Mesh(
          new THREE.BoxGeometry(
            0.11,
            radius * 0.65,
            0.16
          ),
          activeMaterial
        );

        blade.position.y = radius * 0.63;
        blade.rotation.y = 0.35;

        pivot.add(blade);
        group.add(pivot);
      }

      engine.add(group);
      rotors.push(group);
    }

    // Conceptual fan, compressor and turbine stages.
    rotor(2.30, 1.15, 20);
    rotor(1.45, 1.02, 18);
    rotor(0.75, 0.88, 16);
    rotor(-0.15, 0.75, 16);
    rotor(-1.20, 0.70, 14);
    rotor(-2.10, 0.65, 12);

    // Floor and coordinate reference.
    const grid = new THREE.GridHelper(
      14,
      28,
      0x375466,
      0x203540
    );

    grid.position.y = -1.4;
    scene.add(grid);

    const resize = () => {
      const width = Math.max(container.clientWidth, 1);
      const height = 340;

      renderer.setSize(width, height);

      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };

    resize();

    const observer = new ResizeObserver(resize);
    observer.observe(container);

    const clock = new THREE.Clock();
    let frame = 0;
    let previousTime = 0;

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    function animate() {
      frame = requestAnimationFrame(animate);

      const time = clock.getElapsedTime();
      const delta = Math.min(time - previousTime, 0.05);
      previousTime = time;

      const currentHealth = healthRef.current;

      const color =
        currentHealth >= 70
          ? 0x45e0b8
          : currentHealth >= 35
          ? 0xf4b658
          : 0xff536d;

      activeMaterial.color.setHex(color);
      activeMaterial.emissive.setHex(color);

      if (!reducedMotion) {
        rotors.forEach((group, index) => {
          group.rotation.x += delta * (2 + index * 0.25);
        });
      }

      controls.update();
      renderer.render(scene, camera);
    }

    animate();

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      controls.dispose();

      const materials = new Set<THREE.Material>();

      scene.traverse((object) => {
        if (object instanceof THREE.Mesh) {
          object.geometry.dispose();

          if (Array.isArray(object.material)) {
            object.material.forEach((m) => materials.add(m));
          } else {
            materials.add(object.material);
          }
        }
      });

      materials.forEach((m) => m.dispose());

      grid.geometry.dispose();

      if (Array.isArray(grid.material)) {
        grid.material.forEach((m) => m.dispose());
      } else {
        grid.material.dispose();
      }

      renderer.dispose();
      renderer.domElement.remove();
    };

  }, []);

  return (
    <div>
      {!available && (
        <p>3D visualization requires WebGL support.</p>
      )}

      <div
        ref={host}
        style={{
          minHeight: 340,
          borderRadius: 10,
          overflow: "hidden",
          background:
            "radial-gradient(ellipse, #193b4c, #081722)"
        }}
      />

      <p className="sub">
        Conceptual turbofan digital twin — drag to rotate,
        scroll to zoom.
      </p>

      <p className="sub">
        Model health: {health.toFixed(1)}% ·
        Simulation visualization, not physical engine control.
      </p>
    </div>
  );
}
