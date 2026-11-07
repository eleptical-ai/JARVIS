package com.vivekshende.jarvis

import java.io.File
import java.security.MessageDigest

/** Verifies a downloaded model against a pinned upstream size and SHA-256 digest. */
object ModelIntegrity {
    fun matches(file: File, expectedSizeBytes: Long, expectedSha256: String): Boolean {
        if (!file.isFile || expectedSizeBytes <= 0 || file.length() != expectedSizeBytes) {
            return false
        }
        val expectedDigest = decodeSha256(expectedSha256) ?: return false
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().buffered().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                if (count > 0) digest.update(buffer, 0, count)
            }
        }
        return MessageDigest.isEqual(digest.digest(), expectedDigest)
    }

    private fun decodeSha256(value: String): ByteArray? {
        if (value.length != 64 || value.any { it !in '0'..'9' && it !in 'a'..'f' }) {
            return null
        }
        return ByteArray(32) { index ->
            value.substring(index * 2, index * 2 + 2).toInt(16).toByte()
        }
    }
}
