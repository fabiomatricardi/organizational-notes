/* verify_blob.js -- prove a published blob opens, without a browser.
 *
 * The encryptor lives in this repository and the viewer's decryption lives in
 * another one. They share a wire format by hand, so a change on either side
 * can break every published copy silently. This runs the viewer's algorithm
 * (js/crypto.js) against a blob and says whether it opens.
 *
 *   node tools/verify_blob.js <blob> <password>
 *   node tools/verify_blob.js "C:\myAI\20261007.personalDB_online\data\log.enc" "<password>"
 *
 * Exit code 0 = decrypts, 1 = does not. Needs Node 20+ (WebCrypto).
 */
"use strict";

const fs = require("fs");
const { webcrypto } = require("crypto");

const MAGIC = "PLOG1";
const PBKDF2_ITERATIONS = 200000; // must match tools/encrypt.py

async function decryptBlob(password, blob) {
  if (blob.length < 33 + 16) throw new Error("Encrypted blob is too short");

  const magic = new TextDecoder().decode(blob.slice(0, 5));
  if (magic !== MAGIC) throw new Error("Not a recognized blob (magic " + magic + ")");

  const salt = blob.slice(5, 21);
  const iv = blob.slice(21, 33);
  const ciphertext = blob.slice(33);

  const passwordKey = await webcrypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(password),
    "PBKDF2",
    false,
    ["deriveKey"]
  );
  const key = await webcrypto.subtle.deriveKey(
    { name: "PBKDF2", salt, iterations: PBKDF2_ITERATIONS, hash: "SHA-256" },
    passwordKey,
    { name: "AES-GCM", length: 256 },
    false,
    ["decrypt"]
  );
  const plain = await webcrypto.subtle.decrypt({ name: "AES-GCM", iv }, key, ciphertext);
  return Buffer.from(plain);
}

(async () => {
  const [blobPath, password] = process.argv.slice(2);
  if (!blobPath || !password) {
    console.error("usage: node tools/verify_blob.js <blob> <password>");
    process.exit(1);
  }

  const blob = new Uint8Array(fs.readFileSync(blobPath));
  const db = await decryptBlob(password, blob);

  const header = db.subarray(0, 15).toString("latin1");
  if (header !== "SQLite format 3") {
    throw new Error("decrypted, but not a SQLite database (header: " + JSON.stringify(header) + ")");
  }

  const written = fs.statSync(blobPath).mtime.toISOString();
  console.log("OK  " + blobPath);
  console.log("    blob       " + blob.length + " bytes, written " + written);
  console.log("    database   " + db.length + " bytes");
  console.log("    sqlite     " + header);
})().catch((err) => {
  console.error("FAILED  " + err.message);
  process.exit(1);
});
