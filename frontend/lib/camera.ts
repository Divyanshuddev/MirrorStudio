import type { CameraDeviceInfo } from "@/types";

export interface StartCameraOptions {
  deviceId?: string;
  facingMode?: "user" | "environment";
}

export function isCameraSupported(): boolean {
  return (
    typeof navigator !== "undefined" &&
    Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)
  );
}

export async function startCameraStream(
  options: StartCameraOptions = {}
): Promise<MediaStream> {
  if (!isCameraSupported()) {
    throw new Error("CAMERA_UNSUPPORTED");
  }

  const videoConstraints: MediaTrackConstraints = {
    width: { ideal: 1600 },
    height: { ideal: 1200 },
    aspectRatio: { ideal: 4 / 3 },
  };

  if (options.deviceId) {
    videoConstraints.deviceId = { exact: options.deviceId };
  } else {
    videoConstraints.facingMode = { ideal: options.facingMode || "user" };
  }

  try {
    return await navigator.mediaDevices.getUserMedia({
      video: videoConstraints,
      audio: false,
    });
  } catch (err) {
    // Fallback to relaxed constraints if strict 4:3 / deviceId fails
    const name = err instanceof DOMException ? err.name : "";
    if (name === "OverconstrainedError" || name === "ConstraintNotSatisfiedError") {
      return await navigator.mediaDevices.getUserMedia({
        video: { facingMode: options.facingMode || "user" },
        audio: false,
      });
    }
    throw err;
  }
}

export function stopCameraStream(stream: MediaStream | null | undefined): void {
  if (!stream) return;
  for (const track of stream.getTracks()) {
    try {
      track.stop();
    } catch {
      // Ignore already stopped tracks
    }
  }
}

export async function listVideoDevices(): Promise<CameraDeviceInfo[]> {
  if (
    typeof navigator === "undefined" ||
    !navigator.mediaDevices ||
    !navigator.mediaDevices.enumerateDevices
  ) {
    return [];
  }
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    return devices
      .filter((d) => d.kind === "videoinput")
      .map((d, index) => ({
        deviceId: d.deviceId,
        label: d.label || `Camera ${index + 1}`,
      }));
  } catch {
    return [];
  }
}

export function classifyCameraError(err: unknown): {
  status: "denied" | "not-found" | "error";
  message: string;
} {
  if (err instanceof Error && err.message === "CAMERA_UNSUPPORTED") {
    return {
      status: "error",
      message:
        "Camera access requires a modern browser over HTTPS or localhost.",
    };
  }
  if (err instanceof DOMException) {
    if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
      return {
        status: "denied",
        message:
          "Camera permission was denied. Please allow camera access in your browser site settings and click Retry.",
      };
    }
    if (err.name === "NotFoundError" || err.name === "DevicesNotFoundError") {
      return {
        status: "not-found",
        message:
          "No webcam or camera device was detected on this device.",
      };
    }
    if (err.name === "NotReadableError" || err.name === "TrackStartError") {
      return {
        status: "error",
        message:
          "Your camera appears to be in use by another application. Close other video apps and try again.",
      };
    }
  }
  return {
    status: "error",
    message:
      "Unable to access your camera. Please check your device connection and browser permissions.",
  };
}
