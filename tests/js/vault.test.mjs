import test from "node:test";
import assert from "node:assert/strict";
import {
  createVaultSession,
  sealVault,
  unlockVault,
  validateEnvelope,
} from "../../assets/js/infrastructure/vault.mjs";

const config = {
  vault: {
    envelope_format: "dividendos-encrypted-vault",
    envelope_version: 1,
    payload_version: 1,
    minimum_passphrase_length: 12,
    key_derivation: { name: "PBKDF2", hash: "SHA-256", iterations: 1000 },
    cipher: { name: "AES-GCM", key_length: 256, iv_bytes: 12, salt_bytes: 16 },
  },
};

test("encrypted vault round-trips and ciphertext contains no holding text", async () => {
  const session = await createVaultSession("correct horse battery", config);
  const vault = {
    ...session.vault,
    holdings: [{ ticker: "SECRET-TICKER" }],
  };
  const envelope = await sealVault(session, vault, config);
  validateEnvelope(envelope, config);
  assert.equal(JSON.stringify(envelope).includes("SECRET-TICKER"), false);
  const unlocked = await unlockVault(envelope, "correct horse battery", config);
  assert.equal(unlocked.vault.holdings[0].ticker, "SECRET-TICKER");
});

test("wrong passphrase cannot return partial data", async () => {
  const session = await createVaultSession("correct horse battery", config);
  const envelope = await sealVault(session, session.vault, config);
  await assert.rejects(
    unlockVault(envelope, "wrong password value", config),
    /違うか、保管庫が破損/,
  );
});

