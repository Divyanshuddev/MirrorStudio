"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { Header } from "./components/Header";
import { CameraPreview } from "./components/CameraPreview";
import { CameraControls } from "./components/CameraControls";
import { FrameGallery } from "./components/FrameGallery";
import { PhotoPreview } from "./components/PhotoPreview";
import { AboutModal } from "./components/AboutModal";
import {
  ALL_FRAMES,
  buildCategoryList,
  fetchFramesFromApi,
  loadFavoriteIds,
  loadStudioPreferences,
  processImageViaBackend,
  saveFavoriteIds,
  saveStudioPreferences,
} from "@/lib/frames";
import {
  classifyCameraError,
  listVideoDevices,
  startCameraStream,
  stopCameraStream,
} from "@/lib/camera";
import {
  DEFAULT_ADJUSTMENTS,
  captureRawVideoSnapshot,
  composeFramedPhoto,
  exportFramedBlob,
  triggerBlobDownload,
} from "@/lib/canvas";
import type {
  CameraDeviceInfo,
  CameraStatus,
  CapturedPhoto,
  FrameCategoryId,
  FrameMetadata,
  PhotoAdjustments,
} from "@/types";

export default function MirrorStudioPage() {
  const [frames, setFrames] = useState<FrameMetadata[]>(ALL_FRAMES);
  const [backendOnline, setBackendOnline] = useState(false);

  const [selectedFrame, setSelectedFrame] = useState<FrameMetadata>(
    () => ALL_FRAMES.find((f) => f.id === "social-01") || ALL_FRAMES[0]
  );
  const [activeCategory, setActiveCategory] = useState<FrameCategoryId>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [favoriteIds, setFavoriteIds] = useState<string[]>([]);

  const [cameraStatus, setCameraStatus] = useState<CameraStatus>("idle");
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [isMirrored, setIsMirrored] = useState(true);
  const [facingMode, setFacingMode] = useState<"user" | "environment">("user");
  const [devices, setDevices] = useState<CameraDeviceInfo[]>([]);
  const [activeDeviceIndex, setActiveDeviceIndex] = useState(0);

  const [countdownSeconds, setCountdownSeconds] = useState<0 | 3 | 5>(3);
  const [countdownValue, setCountdownValue] = useState<number | null>(null);
  const [showFlash, setShowFlash] = useState(false);

  const [capturedPhotos, setCapturedPhotos] = useState<CapturedPhoto[]>([]);
  const [activePhotoId, setActivePhotoId] = useState<string | null>(null);
  const [isExporting, setIsExporting] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const [activeNav, setActiveNav] = useState<"home" | "frames" | "about">("home");
  const [isAboutOpen, setIsAboutOpen] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const countdownTimerRef = useRef<number | null>(null);
  const workspaceRef = useRef<HTMLDivElement | null>(null);

  const showToast = useCallback((msg: string) => {
    setToastMessage(msg);
    window.setTimeout(() => {
      setToastMessage((prev) => (prev === msg ? null : prev));
    }, 3200);
  }, []);

  // Load local preferences, favorites, and optional FastAPI catalog on mount
  useEffect(() => {
    const rafId = window.requestAnimationFrame(() => {
      setFavoriteIds(loadFavoriteIds());
      const prefs = loadStudioPreferences();
      setCountdownSeconds(prefs.countdownSeconds);
      const savedFrame = ALL_FRAMES.find((f) => f.id === prefs.lastFrameId);
      if (savedFrame) {
        setSelectedFrame(savedFrame);
      }
    });

    let cancelled = false;
    fetchFramesFromApi().then(({ frames: apiFrames, backendOnline: online }) => {
      if (cancelled) return;
      setFrames(apiFrames);
      setBackendOnline(online);
    });

    return () => {
      cancelled = true;
      window.cancelAnimationFrame(rafId);
    };
  }, []);

  // Persist countdown & active frame locally
  useEffect(() => {
    saveStudioPreferences({
      countdownSeconds,
      lastFrameId: selectedFrame.id,
    });
  }, [countdownSeconds, selectedFrame.id]);

  // Stop camera tracks cleanly when leaving the page or unmounting
  const stopCamera = useCallback(() => {
    if (countdownTimerRef.current !== null) {
      window.clearInterval(countdownTimerRef.current);
      countdownTimerRef.current = null;
    }
    setCountdownValue(null);
    stopCameraStream(streamRef.current);
    streamRef.current = null;
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraStatus("idle");
    setCameraError(null);
  }, []);

  useEffect(() => {
    const handleVisibilityOrExit = () => {
      if (document.visibilityState === "hidden") {
        // Keep tracks stopped only on unload; pagehide handles leaving workspace
      }
    };
    const handlePageHide = () => {
      stopCameraStream(streamRef.current);
      streamRef.current = null;
    };
    window.addEventListener("pagehide", handlePageHide);
    document.addEventListener("visibilitychange", handleVisibilityOrExit);
    return () => {
      window.removeEventListener("pagehide", handlePageHide);
      document.removeEventListener("visibilitychange", handleVisibilityOrExit);
      if (countdownTimerRef.current !== null) {
        window.clearInterval(countdownTimerRef.current);
      }
      stopCameraStream(streamRef.current);
      streamRef.current = null;
    };
  }, []);

  // Track fullscreen changes
  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  const attachStreamToVideo = useCallback(async (stream: MediaStream) => {
    streamRef.current = stream;
    const video = videoRef.current;
    if (!video) return;
    video.srcObject = stream;
    try {
      await video.play();
    } catch {
      // Autoplay handled by muted + playsInline
    }
  }, []);

  const startCamera = useCallback(
    async (opts?: { deviceId?: string; targetFacing?: "user" | "environment" }) => {
      setCameraStatus("requesting");
      setCameraError(null);
      stopCameraStream(streamRef.current);
      streamRef.current = null;

      try {
        const nextFacing = opts?.targetFacing || facingMode;
        const stream = await startCameraStream({
          deviceId: opts?.deviceId,
          facingMode: opts?.deviceId ? undefined : nextFacing,
        });
        await attachStreamToVideo(stream);
        setCameraStatus("active");

        const found = await listVideoDevices();
        setDevices(found);
        if (found.length > 0) {
          const activeTrack = stream.getVideoTracks()[0];
          const activeId = activeTrack?.getSettings()?.deviceId;
          const idx = found.findIndex((d) => d.deviceId === activeId);
          if (idx >= 0) setActiveDeviceIndex(idx);
        }
      } catch (err) {
        const classified = classifyCameraError(err);
        setCameraStatus(classified.status);
        setCameraError(classified.message);
      }
    },
    [attachStreamToVideo, facingMode]
  );

  const handleSwitchCamera = useCallback(async () => {
    if (cameraStatus !== "active") return;
    if (devices.length > 1) {
      const nextIdx = (activeDeviceIndex + 1) % devices.length;
      setActiveDeviceIndex(nextIdx);
      const nextDevice = devices[nextIdx];
      await startCamera({ deviceId: nextDevice.deviceId });
      showToast(`Switched to ${nextDevice.label}`);
    } else {
      const nextFacing = facingMode === "user" ? "environment" : "user";
      setFacingMode(nextFacing);
      // Mirror front-facing camera by default, un-mirror rear camera
      setIsMirrored(nextFacing === "user");
      await startCamera({ targetFacing: nextFacing });
      showToast(nextFacing === "user" ? "Front camera active" : "Rear camera active");
    }
  }, [activeDeviceIndex, cameraStatus, devices, facingMode, showToast, startCamera]);

  const executePhotoCapture = useCallback(async () => {
    const video = videoRef.current;
    if (!video || cameraStatus !== "active") return;

    setShowFlash(true);
    window.setTimeout(() => setShowFlash(false), 450);

    try {
      const rawDataUrl = captureRawVideoSnapshot(video);
      const adjustments = { ...DEFAULT_ADJUSTMENTS };
      const compositeDataUrl = await composeFramedPhoto(
        rawDataUrl,
        selectedFrame.assetPath,
        adjustments
      );

      const newPhoto: CapturedPhoto = {
        id: `shot-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        rawDataUrl,
        compositeDataUrl,
        frameId: selectedFrame.id,
        frameName: selectedFrame.name,
        adjustments,
        capturedAt: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };

      setCapturedPhotos((prev) => [newPhoto, ...prev]);
      setActivePhotoId(newPhoto.id);
      showToast(`Captured with ${selectedFrame.name}`);
    } catch (err) {
      console.error(err);
      showToast("Could not capture frame from camera.");
    }
  }, [cameraStatus, selectedFrame, showToast]);

  const handleCaptureClick = useCallback(() => {
    if (cameraStatus !== "active" || countdownValue !== null) return;

    if (countdownSeconds === 0) {
      void executePhotoCapture();
      return;
    }

    let remaining = countdownSeconds;
    setCountdownValue(remaining);

    countdownTimerRef.current = window.setInterval(() => {
      remaining -= 1;
      if (remaining > 0) {
        setCountdownValue(remaining);
      } else {
        if (countdownTimerRef.current !== null) {
          window.clearInterval(countdownTimerRef.current);
          countdownTimerRef.current = null;
        }
        setCountdownValue(null);
        void executePhotoCapture();
      }
    }, 950);
  }, [cameraStatus, countdownSeconds, countdownValue, executePhotoCapture]);

  const handleToggleFavorite = useCallback((frameId: string) => {
    setFavoriteIds((prev) => {
      const exists = prev.includes(frameId);
      const next = exists ? prev.filter((id) => id !== frameId) : [...prev, frameId];
      saveFavoriteIds(next);
      return next;
    });
  }, []);

  const activePhoto = useMemo(
    () => capturedPhotos.find((p) => p.id === activePhotoId) || null,
    [capturedPhotos, activePhotoId]
  );

  const handleUpdateAdjustments = useCallback(
    async (nextAdjustments: PhotoAdjustments) => {
      if (!activePhoto) return;
      const frame = frames.find((f) => f.id === activePhoto.frameId) || selectedFrame;
      try {
        const updatedComposite = await composeFramedPhoto(
          activePhoto.rawDataUrl,
          frame.assetPath,
          nextAdjustments
        );
        setCapturedPhotos((prev) =>
          prev.map((item) =>
            item.id === activePhoto.id
              ? {
                  ...item,
                  adjustments: nextAdjustments,
                  compositeDataUrl: updatedComposite,
                }
              : item
          )
        );
      } catch (err) {
        console.error(err);
      }
    },
    [activePhoto, frames, selectedFrame]
  );

  const handleResetAdjustments = useCallback(() => {
    void handleUpdateAdjustments({ ...DEFAULT_ADJUSTMENTS });
  }, [handleUpdateAdjustments]);

  const handleDownloadLocal = useCallback(
    async (format: "png" | "jpeg", targetPhoto?: CapturedPhoto) => {
      const photo = targetPhoto || activePhoto;
      if (!photo) return;
      const frame = frames.find((f) => f.id === photo.frameId) || selectedFrame;
      setIsExporting(true);
      try {
        const blob = await exportFramedBlob(
          photo.rawDataUrl,
          frame.assetPath,
          photo.adjustments,
          format
        );
        const ext = format === "jpeg" ? "jpg" : "png";
        triggerBlobDownload(blob, `mirror-studio-${frame.id}.${ext}`);
        showToast(`Downloaded ${ext.toUpperCase()} portrait`);
      } catch (err) {
        console.error(err);
        showToast("Download failed. Please try again.");
      } finally {
        setIsExporting(false);
      }
    },
    [activePhoto, frames, selectedFrame, showToast]
  );

  const handleDownloadViaBackend = useCallback(
    async (format: "png" | "jpeg") => {
      if (!activePhoto) return;
      setIsExporting(true);
      try {
        const blob = await processImageViaBackend(
          activePhoto.rawDataUrl,
          activePhoto.frameId,
          activePhoto.adjustments,
          format
        );
        const ext = format === "jpeg" ? "jpg" : "png";
        triggerBlobDownload(blob, `mirror-studio-hq-${activePhoto.frameId}.${ext}`);
        showToast("Rendered & downloaded via FastAPI Pillow");
      } catch (err) {
        console.error(err);
        showToast("Server render failed; try local Canvas download.");
      } finally {
        setIsExporting(false);
      }
    },
    [activePhoto, showToast]
  );

  const handleRetake = useCallback(() => {
    setActivePhotoId(null);
    workspaceRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    if (cameraStatus !== "active") {
      void startCamera();
    }
  }, [cameraStatus, startCamera]);

  const handleNavigate = useCallback((section: "home" | "frames" | "about") => {
    setActiveNav(section);
    if (section === "about") {
      setIsAboutOpen(true);
      return;
    }
    if (section === "frames") {
      document
        .getElementById("frames-gallery")
        ?.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  const handleToggleFullscreen = useCallback(async () => {
    try {
      if (!document.fullscreenElement) {
        await document.documentElement.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch {
      showToast("Fullscreen mode is restricted by your browser.");
    }
  }, [showToast]);

  const categories = useMemo(
    () => buildCategoryList(frames, favoriteIds.length),
    [frames, favoriteIds.length]
  );

  const canSwitchCamera = devices.length > 1 || cameraStatus === "active";

  return (
    <div className="min-h-screen bg-[#109457] text-[#111312]">
      <Header
        activeNav={activeNav}
        onNavigate={handleNavigate}
        isFullscreen={isFullscreen}
        onToggleFullscreen={handleToggleFullscreen}
        backendOnline={backendOnline}
      />

      {/* Toast Notification */}
      {toastMessage && (
        <div
          role="status"
          className="fixed bottom-5 right-5 z-50 rounded-full border-2 border-[#111312] bg-[#E8ECE9] px-4 py-2 text-xs font-bold text-[#111312] shadow-[3px_3px_0px_#111312]"
        >
          {toastMessage}
        </div>
      )}

      <main ref={workspaceRef} className="mx-auto max-w-[1440px] px-4 py-5 sm:px-6 lg:px-8 lg:py-7">
        {/* Studio Header Strip */}
        <div className="mb-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <div className="mb-1 inline-flex items-center gap-2 rounded-full border-2 border-[#111312] bg-[#E8ECE9] px-3 py-0.5 font-mono text-[11px] font-bold text-[#111312] shadow-[2px_2px_0px_#111312]">
              <span>DESIGN GALLERY</span>
              <span className="h-2 w-2 rounded-full bg-[#109457]" />
              <span>2026</span>
            </div>
            <h1 className="font-display text-2xl font-extrabold tracking-tight text-[#F4F7F5] uppercase drop-shadow-[2px_2px_0px_#111312] sm:text-4xl">
              Virtual Mirror Studio*
            </h1>
            <p className="mt-1 text-sm font-medium text-[#E8ECE9]">
              Try {frames.length} handcrafted decorative mirror frames live on your camera and save portraits instantly.
            </p>
          </div>
          <div className="inline-flex items-center gap-2 self-start rounded-full border-2 border-[#111312] bg-[#E8ECE9] px-3.5 py-1.5 text-xs font-bold text-[#111312] shadow-[2px_2px_0px_#111312] sm:self-auto">
            <ShieldCheck className="h-3.5 w-3.5 text-[#109457]" />
            <span>No login · Local Canvas processing</span>
          </div>
        </div>

        {/* Main Two-Column Workspace */}
        <div className="grid gap-6 lg:grid-cols-12 lg:items-start">
          {/* Left Column: Live Mirror Stage + Controls */}
          <div className="lg:col-span-7">
            <CameraPreview
              videoRef={videoRef}
              cameraStatus={cameraStatus}
              errorMessage={cameraError}
              selectedFrame={selectedFrame}
              isMirrored={isMirrored}
              countdownValue={countdownValue}
              showFlash={showFlash}
              onStartCamera={() => void startCamera()}
            />

            <CameraControls
              cameraStatus={cameraStatus}
              isMirrored={isMirrored}
              countdownSeconds={countdownSeconds}
              isCountingDown={countdownValue !== null}
              devices={devices}
              canSwitchCamera={canSwitchCamera}
              onStartCamera={() => void startCamera()}
              onStopCamera={stopCamera}
              onToggleMirror={() => setIsMirrored((m) => !m)}
              onSwitchCamera={() => void handleSwitchCamera()}
              onCycleCountdown={() =>
                setCountdownSeconds((c) => (c === 3 ? 5 : c === 5 ? 0 : 3))
              }
              onCapture={handleCaptureClick}
            />

            <p className="mt-2.5 inline-block rounded-lg border border-[#111312]/40 bg-[#E8ECE9]/90 px-3 py-1.5 text-xs font-medium text-[#111312]">
              Tip: Your live mirror preview is mirrored by default for natural posing, while captures save in standard photo orientation (flippable anytime in the editor).
            </p>
          </div>

          {/* Right Column: Interactive 100-Frame Gallery */}
          <div className="lg:col-span-5">
            <FrameGallery
              frames={frames}
              categories={categories}
              selectedFrame={selectedFrame}
              activeCategory={activeCategory}
              searchQuery={searchQuery}
              favoriteIds={favoriteIds}
              onSelectFrame={(frame) => setSelectedFrame(frame)}
              onSelectCategory={setActiveCategory}
              onSearchChange={setSearchQuery}
              onToggleFavorite={handleToggleFavorite}
            />
          </div>
        </div>

        {/* Bottom Section: Active Captured Photo Editor + Recently Captured Photographs */}
        <PhotoPreview
          photos={capturedPhotos}
          activePhoto={activePhoto}
          isExporting={isExporting}
          backendOnline={backendOnline}
          onSelectPhoto={(photo) => setActivePhotoId(photo.id)}
          onClosePreview={() => setActivePhotoId(null)}
          onUpdateAdjustments={(next) => void handleUpdateAdjustments(next)}
          onResetAdjustments={handleResetAdjustments}
          onRetake={handleRetake}
          onDeletePhoto={(id) => {
            setCapturedPhotos((prev) => prev.filter((p) => p.id !== id));
            if (activePhotoId === id) setActivePhotoId(null);
          }}
          onDownloadLocal={(fmt, photo) => void handleDownloadLocal(fmt, photo)}
          onDownloadViaBackend={(fmt) => void handleDownloadViaBackend(fmt)}
        />
      </main>

      <AboutModal
        isOpen={isAboutOpen}
        onClose={() => {
          setIsAboutOpen(false);
          setActiveNav("home");
        }}
      />
    </div>
  );
}
