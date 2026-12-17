"use client";

import type { Feature, FeatureCollection, Point } from "geojson";
import * as maplibregl from "maplibre-gl";
import { useEffect, useMemo, useRef } from "react";

import { entityCoordinates, type WorldEntity } from "@/lib/api";

interface WorldMapProps {
  /** Entities to plot — the caller applies layer/LOD filtering so this
   * component never renders the entire registry at once (§4.6). */
  entities: WorldEntity[];
  selectedEntityId: string | null;
  onSelectEntity: (entityId: string) => void;
  /** Receives the live map instance for external controls (zoom, fly-to). */
  onMapReady?: (map: maplibregl.Map | null) => void;
}

const CLUSTER_SOURCE = "entities";

/**
 * Interactive Earth (WORLDOS.md §4.6).
 *
 * Engine decision (Phase 3): MapLibre GL with globe projection and tokenless
 * OpenStreetMap raster tiles — CesiumJS remains the alternative named in
 * §4.6 and can replace this viewer behind the same props later. Entity
 * points use MapLibre's GeoJSON clustering (level-of-detail: clusters
 * expand on zoom instead of drawing every point), and click targets are
 * handled for clusters (zoom in) and individual entities (inspect).
 */
export function WorldMap({
  entities,
  selectedEntityId,
  onSelectEntity,
  onMapReady,
}: WorldMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const onSelectRef = useRef(onSelectEntity);
  useEffect(() => {
    onSelectRef.current = onSelectEntity;
  }, [onSelectEntity]);

  const features = useMemo<Feature<Point>[]>(() => {
    const result: Feature<Point>[] = [];
    for (const entity of entities) {
      const coordinates = entityCoordinates(entity);
      if (!coordinates) continue;
      result.push({
        type: "Feature",
        geometry: { type: "Point", coordinates },
        properties: { entityId: entity.id, name: entity.entity_name },
      });
    }
    return result;
  }, [entities]);

  const featureCollection = useMemo<FeatureCollection<Point>>(
    () => ({ type: "FeatureCollection", features }),
    [features],
  );
  const featureCollectionRef = useRef(featureCollection);
  useEffect(() => {
    featureCollectionRef.current = featureCollection;
  }, [featureCollection]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        sky: {
          "sky-color": "#050A12",
          "horizon-color": "#1B3A5C",
          "fog-color": "#0A1220",
          "sky-horizon-blend": 0.6,
          "horizon-fog-blend": 0.6,
          "fog-ground-blend": 0.4,
          "atmosphere-blend": ["interpolate", ["linear"], ["zoom"], 0, 1, 10, 0],
        },
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors",
          },
        },
        layers: [
          { id: "space", type: "background", paint: { "background-color": "#050A12" } },
          { id: "osm", type: "raster", source: "osm" },
        ],
      },
      center: [20, 20],
      zoom: 1.2,
      attributionControl: { compact: true },
    });
    mapRef.current = map;
    onMapReady?.(map);
    map.addControl(new maplibregl.NavigationControl({}), "top-right");

    // Gentle idle rotation on the globe (paused on any interaction,
    // resumes after 8s idle; disabled under reduced-motion).
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let rafId = 0;
    let lastInteract = performance.now();
    const markInteract = () => {
      lastInteract = performance.now();
    };
    if (!prefersReducedMotion) {
      for (const eventName of ["mousedown", "touchstart", "wheel", "dragstart"] as const) {
        map.on(eventName, markInteract);
      }
      const rotate = () => {
        if (performance.now() - lastInteract > 8000) {
          try {
            if (map.getProjection().type === "globe") {
              const center = map.getCenter();
              const nextLng = center.lng > 180 ? center.lng - 360 : center.lng + 0.03;
              map.setCenter([nextLng, center.lat]);
            }
          } catch {
            // Projection unavailable — rotation simply skips.
          }
        }
        rafId = requestAnimationFrame(rotate);
      };
      rafId = requestAnimationFrame(rotate);
    }

    map.on("load", () => {
      try {
        map.setProjection({ type: "globe" });
      } catch {
        // Older engines without globe projection keep the mercator view.
      }

      map.addSource(CLUSTER_SOURCE, {
        type: "geojson",
        data: featureCollectionRef.current,
        cluster: true,
        clusterMaxZoom: 14,
        clusterRadius: 50,
      });

      map.addLayer({
        id: "entity-clusters",
        type: "circle",
        source: CLUSTER_SOURCE,
        filter: ["has", "point_count"],
        paint: {
          "circle-color": "#4C9AFF",
          "circle-radius": ["step", ["get", "point_count"], 14, 10, 18, 50, 24],
          "circle-stroke-width": 1,
          "circle-stroke-color": "#080D16",
        },
      });
      map.addLayer({
        id: "entity-cluster-count",
        type: "symbol",
        source: CLUSTER_SOURCE,
        filter: ["has", "point_count"],
        layout: {
          "text-field": ["get", "point_count_abbreviated"],
          "text-size": 12,
        },
        paint: { "text-color": "#F1F5F9" },
      });
      map.addLayer({
        id: "entity-points",
        type: "circle",
        source: CLUSTER_SOURCE,
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": "#38D9E6",
          "circle-radius": 6,
          "circle-stroke-width": 1,
          "circle-stroke-color": "#080D16",
        },
      });
      map.addLayer({
        id: "entity-selected",
        type: "circle",
        source: CLUSTER_SOURCE,
        filter: ["==", ["get", "entityId"], ""],
        paint: {
          "circle-color": "#E9B44C",
          "circle-radius": 10,
          "circle-stroke-width": 2,
          "circle-stroke-color": "#080D16",
        },
      });

      map.on("click", "entity-clusters", async (event) => {
        const feature = event.features?.[0];
        const clusterId = feature?.properties?.cluster_id;
        const source = map.getSource(CLUSTER_SOURCE);
        if (feature == null || clusterId == null || !(source instanceof maplibregl.GeoJSONSource)) {
          return;
        }
        const zoom = await source.getClusterExpansionZoom(clusterId);
        const geometry = feature.geometry;
        if (geometry.type !== "Point") return;
        map.easeTo({ center: geometry.coordinates as [number, number], zoom });
      });

      map.on("click", "entity-points", (event) => {
        const entityId = event.features?.[0]?.properties?.entityId;
        if (typeof entityId === "string") onSelectRef.current(entityId);
      });

      for (const layer of ["entity-clusters", "entity-points"] as const) {
        map.on("mouseenter", layer, () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", layer, () => {
          map.getCanvas().style.cursor = "";
        });
      }
    });

    return () => {
      cancelAnimationFrame(rafId);
      onMapReady?.(null);
      map.remove();
      mapRef.current = null;
    };
    // onMapReady identity is stable via useCallback in callers; init once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Push updated entity sets (layer filter changes, refetches) into the source.
  useEffect(() => {
    const source = mapRef.current?.getSource(CLUSTER_SOURCE);
    if (source instanceof maplibregl.GeoJSONSource) {
      source.setData(featureCollection);
    }
  }, [featureCollection]);

  // Highlight the inspected entity.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.getLayer("entity-selected")) return;
    map.setFilter("entity-selected", [
      "==",
      ["get", "entityId"],
      selectedEntityId ?? "",
    ]);
  }, [selectedEntityId, featureCollection]);

  return (
    <div
      ref={containerRef}
      aria-label="Interactive Earth map"
      className="worldos-map h-full min-h-[420px] w-full flex-1 bg-deep-space [&_.maplibregl-canvas]:outline-none"
    />
  );
}
