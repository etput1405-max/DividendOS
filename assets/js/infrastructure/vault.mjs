const encoder = new TextEncoder();
const decoder = new TextDecoder();

function bytesToBase64(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}

function base64ToBytes(value) {
  const binary = atob(value);
  return Uint8Array.from(binary, (char) => char.charCodeAt(0));
}

function assertConfig(config) {
  const vault = config?.vault;
  if (!vault?.key_derivation?.iterations || !vault?.cipher?.key_length) {
    throw new TypeError("Vault configuration is incomplete");
  }
  return vault;
}

function assertPassphrase(passphrase, vaultConfig) {
  if (String(passphrase).length < vaultConfig.minimum_passphrase_length) {
    throw new TypeError(
      `パスフレーズは${vaultConfig.minimum_passphrase_length}文字以上にしてください`,
    );
  }
}

async function deriveKey(passphrase, salt, vaultConfig) {
  const material = await crypto.subtle.importKey(
    "raw",
    encoder.encode(passphrase),
    { name: vaultConfig.key_derivation.name },
    false,
    ["deriveKey"],
  );
  return crypto.subtle.deriveKey(
    {
      name: vaultConfig.key_derivation.name,
      salt,
      iterations: vaultConfig.key_derivation.iterations,
      hash: vaultConfig.key_derivation.hash,
    },
    material,
    {
      name: vaultConfig.cipher.name,
      length: vaultConfig.cipher.key_length,
    },
    false,
    ["encrypt", "decrypt"],
  );
}

export function emptyVault(now = new Date().toISOString()) {
  return {
    schema_version: 1,
    created_at: now,
    updated_at: now,
    holdings: [],
    watchlist: [],
    preferences: {},
  };
}

export async function createVaultSession(passphrase, config, now = new Date().toISOString()) {
  const vaultConfig = assertConfig(config);
  assertPassphrase(passphrase, vaultConfig);
  const salt = crypto.getRandomValues(new Uint8Array(vaultConfig.cipher.salt_bytes));
  const key = await deriveKey(passphrase, salt, vaultConfig);
  return Object.freeze({ key, salt, vault: emptyVault(now) });
}

export async function sealVault(session, vault, config, now = new Date().toISOString()) {
  const vaultConfig = assertConfig(config);
  const iv = crypto.getRandomValues(new Uint8Array(vaultConfig.cipher.iv_bytes));
  const payload = { ...vault, updated_at: now };
  const ciphertext = await crypto.subtle.encrypt(
    { name: vaultConfig.cipher.name, iv },
    session.key,
    encoder.encode(JSON.stringify(payload)),
  );
  return {
    format: vaultConfig.envelope_format,
    schema_version: vaultConfig.envelope_version,
    updated_at: now,
    kdf: {
      name: vaultConfig.key_derivation.name,
      hash: vaultConfig.key_derivation.hash,
      iterations: vaultConfig.key_derivation.iterations,
      salt: bytesToBase64(session.salt),
    },
    cipher: {
      name: vaultConfig.cipher.name,
      key_length: vaultConfig.cipher.key_length,
      iv: bytesToBase64(iv),
    },
    ciphertext: bytesToBase64(new Uint8Array(ciphertext)),
  };
}

export function validateEnvelope(envelope, config) {
  const vaultConfig = assertConfig(config);
  if (
    envelope?.format !== vaultConfig.envelope_format
    || envelope?.schema_version !== vaultConfig.envelope_version
    || envelope?.kdf?.name !== vaultConfig.key_derivation.name
    || envelope?.kdf?.hash !== vaultConfig.key_derivation.hash
    || envelope?.cipher?.name !== vaultConfig.cipher.name
    || typeof envelope?.ciphertext !== "string"
  ) {
    throw new TypeError("DividendOSの暗号化バックアップ形式ではありません");
  }
  return envelope;
}

export async function unlockVault(envelope, passphrase, config) {
  const vaultConfig = assertConfig(config);
  validateEnvelope(envelope, config);
  assertPassphrase(passphrase, vaultConfig);
  const salt = base64ToBytes(envelope.kdf.salt);
  const iv = base64ToBytes(envelope.cipher.iv);
  const key = await deriveKey(passphrase, salt, {
    ...vaultConfig,
    key_derivation: {
      ...vaultConfig.key_derivation,
      iterations: envelope.kdf.iterations,
    },
  });
  let plaintext;
  try {
    plaintext = await crypto.subtle.decrypt(
      { name: envelope.cipher.name, iv },
      key,
      base64ToBytes(envelope.ciphertext),
    );
  } catch {
    throw new Error("パスフレーズが違うか、保管庫が破損しています");
  }
  const vault = JSON.parse(decoder.decode(plaintext));
  if (
    vault?.schema_version !== vaultConfig.payload_version
    || !Array.isArray(vault?.holdings)
    || !Array.isArray(vault?.watchlist)
  ) {
    throw new TypeError("保管庫の内容が未対応または破損しています");
  }
  return Object.freeze({ key, salt, vault });
}

export class VaultRepository {
  constructor(storage, storageKey) {
    this.storage = storage;
    this.storageKey = storageKey;
  }

  exists() {
    return this.storage.getItem(this.storageKey) !== null;
  }

  loadEnvelope() {
    const raw = this.storage.getItem(this.storageKey);
    return raw ? JSON.parse(raw) : null;
  }

  saveEnvelope(envelope) {
    this.storage.setItem(this.storageKey, JSON.stringify(envelope));
  }

  delete() {
    this.storage.removeItem(this.storageKey);
  }
}

