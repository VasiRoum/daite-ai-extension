/**
 * Browser geolocation API wrapper with permission handling.
 *
 * Provides:
 * - Permission check
 * - Permission request
 * - Current location retrieval
 * - Error handling
 */

export interface Coordinates {
  latitude: number;
  longitude: number;
}

export class LocationPermissionDeniedError extends Error {
  constructor(message: string = 'Location permission denied') {
    super(message);
    this.name = 'LocationPermissionDeniedError';
  }
}

export class LocationUnavailableError extends Error {
  constructor(message: string = 'Location unavailable') {
    super(message);
    this.name = 'LocationUnavailableError';
  }
}

/**
 * Check if geolocation is supported by the browser.
 */
export function isGeolocationSupported(): boolean {
  return 'geolocation' in navigator;
}

/**
 * Check current geolocation permission status.
 *
 * @returns Promise resolving to permission state ('granted', 'denied', 'prompt')
 */
export async function checkLocationPermission(): Promise<PermissionState> {
  if (!isGeolocationSupported()) {
    throw new LocationUnavailableError('Geolocation is not supported by this browser');
  }

  try {
    const permission = await navigator.permissions.query({ name: 'geolocation' });
    return permission.state;
  } catch (error) {
    // Fallback for browsers that don't support permissions API
    return 'prompt';
  }
}

/**
 * Request user's current location with permission handling.
 *
 * Implements just-in-time permission request per GDPR requirements.
 *
 * @param options - Geolocation position options
 * @returns Promise resolving to coordinates
 * @throws LocationPermissionDeniedError if permission denied
 * @throws LocationUnavailableError if location unavailable
 */
export async function requestUserLocation(
  options?: PositionOptions
): Promise<Coordinates> {
  if (!isGeolocationSupported()) {
    throw new LocationUnavailableError('Geolocation is not supported by this browser');
  }

  const defaultOptions: PositionOptions = {
    enableHighAccuracy: false, // Faster, good enough for venue search
    timeout: 10000, // 10 second timeout
    maximumAge: 300000, // Accept 5-minute cached position
    ...options,
  };

  return new Promise((resolve, reject) => {
    navigator.geolocation.getCurrentPosition(
      (position) => {
        resolve({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        });
      },
      (error) => {
        switch (error.code) {
          case error.PERMISSION_DENIED:
            reject(
              new LocationPermissionDeniedError(
                'Location permission denied. Please enable location access in your browser settings.'
              )
            );
            break;
          case error.POSITION_UNAVAILABLE:
            reject(
              new LocationUnavailableError(
                'Location information unavailable. Please check your device settings.'
              )
            );
            break;
          case error.TIMEOUT:
            reject(
              new LocationUnavailableError(
                'Location request timed out. Please try again.'
              )
            );
            break;
          default:
            reject(
              new LocationUnavailableError(
                'An unknown error occurred while retrieving location.'
              )
            );
        }
      },
      defaultOptions
    );
  });
}

/**
 * Watch user's location with continuous updates.
 *
 * @param callback - Function called on each position update
 * @param options - Geolocation position options
 * @returns Watch ID that can be used to clear the watch
 */
export function watchUserLocation(
  callback: (coords: Coordinates) => void,
  options?: PositionOptions
): number {
  if (!isGeolocationSupported()) {
    throw new LocationUnavailableError('Geolocation is not supported by this browser');
  }

  return navigator.geolocation.watchPosition(
    (position) => {
      callback({
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      });
    },
    (error) => {
      console.error('Location watch error:', error);
    },
    options
  );
}

/**
 * Stop watching user's location.
 *
 * @param watchId - Watch ID returned from watchUserLocation
 */
export function clearLocationWatch(watchId: number): void {
  if (isGeolocationSupported()) {
    navigator.geolocation.clearWatch(watchId);
  }
}

/**
 * Calculate distance between two coordinates using Haversine formula.
 *
 * @param coord1 - First coordinate
 * @param coord2 - Second coordinate
 * @returns Distance in meters
 */
export function calculateDistance(coord1: Coordinates, coord2: Coordinates): number {
  const R = 6371000; // Earth radius in meters
  const lat1 = (coord1.latitude * Math.PI) / 180;
  const lat2 = (coord2.latitude * Math.PI) / 180;
  const deltaLat = ((coord2.latitude - coord1.latitude) * Math.PI) / 180;
  const deltaLon = ((coord2.longitude - coord1.longitude) * Math.PI) / 180;

  const a =
    Math.sin(deltaLat / 2) * Math.sin(deltaLat / 2) +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(deltaLon / 2) * Math.sin(deltaLon / 2);

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));

  return R * c;
}
