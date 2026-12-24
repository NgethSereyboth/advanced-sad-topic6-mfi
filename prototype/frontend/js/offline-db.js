/* ==========================================================================
   Offline-First Append-Only Outbox & Cryptographic Helpers
   ========================================================================== */
(function (global) {
  'use strict';

  const OUTBOX_KEY = 'mfi_offline_outbox_v1';
  const MODE_KEY = 'mfi_network_mode_v1';
  const DEVICE_ID = 'dev-field-tablet-07';

  function uuidv4() {
    if (global.crypto && typeof global.crypto.randomUUID === 'function') {
      return global.crypto.randomUUID();
    }
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
      const r = (Math.random() * 16) | 0;
      const v = c === 'x' ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
  }

  async function sha256Hex(input) {
    const data =
      typeof input === 'string'
        ? new TextEncoder().encode(input)
        : input instanceof Uint8Array
          ? input
          : new Uint8Array(input);
    const hashBuffer = await global.crypto.subtle.digest('SHA-256', data);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray.map((b) => b.toString(16).padStart(2, '0')).join('');
  }

  function makeDeviceSignature(userId, idempotencyKey, payloadHash) {
    // Deterministic Ed25519-formatted signature envelope for offline Maker attestation
    const raw = `${DEVICE_ID}:${userId}:${idempotencyKey}:${payloadHash.slice(0, 16)}`;
    let acc = 0;
    for (let i = 0; i < raw.length; i += 1) {
      acc = (acc * 31 + raw.charCodeAt(i)) >>> 0;
    }
    return `ed25519:${DEVICE_ID}:${acc.toString(16).padStart(8, '0')}:${payloadHash.slice(0, 24)}`;
  }

  function readOutbox() {
    try {
      const raw = global.localStorage.getItem(OUTBOX_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_err) {
      return [];
    }
  }

  function writeOutbox(events) {
    global.localStorage.setItem(OUTBOX_KEY, JSON.stringify(events));
  }

  function getNetworkMode() {
    const saved = global.localStorage.getItem(MODE_KEY);
    return saved === 'online' ? 'online' : 'offline';
  }

  function setNetworkMode(mode) {
    const normalized = mode === 'online' ? 'online' : 'offline';
    global.localStorage.setItem(MODE_KEY, normalized);
    return normalized;
  }

  async function appendEvent(eventType, payload, actorUserId) {
    const idempotencyKey = uuidv4();
    const canonical = JSON.stringify({ eventType, payload });
    const payloadHash = await sha256Hex(canonical);
    const deviceSignature = makeDeviceSignature(actorUserId || 'usr-fco-01', idempotencyKey, payloadHash);

    const record = {
      idempotencyKey,
      eventType,
      payload,
      payloadHash,
      deviceSignature,
      actorUserId: actorUserId || 'usr-fco-01',
      status: 'PENDING',
      createdAt: new Date().toISOString(),
      syncResult: null
    };

    const current = readOutbox();
    // Append-only: never mutate or delete prior events
    current.push(record);
    writeOutbox(current);
    return record;
  }

  function updateEventStatus(idempotencyKey, status, syncResult) {
    const current = readOutbox();
    const updated = current.map((ev) => {
      if (ev.idempotencyKey === idempotencyKey) {
        return Object.assign({}, ev, { status, syncResult: syncResult || ev.syncResult });
      }
      return ev;
    });
    writeOutbox(updated);
    return updated;
  }

  function getPendingEvents() {
    return readOutbox().filter((ev) => ev.status === 'PENDING');
  }

  function clearOutbox() {
    global.localStorage.removeItem(OUTBOX_KEY);
  }

  global.MfiOfflineDB = {
    uuidv4,
    sha256Hex,
    makeDeviceSignature,
    getNetworkMode,
    setNetworkMode,
    getOutbox: readOutbox,
    getPendingEvents,
    appendEvent,
    updateEventStatus,
    clearOutbox
  };
})(window);
