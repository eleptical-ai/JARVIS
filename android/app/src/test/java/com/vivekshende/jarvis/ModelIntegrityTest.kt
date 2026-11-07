package com.vivekshende.jarvis

import java.io.File
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ModelIntegrityTest {
    private val helloSha256 =
        "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"

    private fun withTempFile(content: String, block: (File) -> Unit) {
        val file = File.createTempFile("jarvis-model-integrity-", ".bin")
        try {
            file.writeText(content)
            block(file)
        } finally {
            file.delete()
        }
    }

    @Test
    fun acceptsExpectedSizeAndSha256() = withTempFile("hello") { file ->
        assertTrue(ModelIntegrity.matches(file, 5L, helloSha256))
    }

    @Test
    fun rejectsTamperedContentWithSameSize() = withTempFile("jello") { file ->
        assertFalse(ModelIntegrity.matches(file, 5L, helloSha256))
    }

    @Test
    fun rejectsUnexpectedSize() = withTempFile("hello") { file ->
        assertFalse(ModelIntegrity.matches(file, 4L, helloSha256))
    }

    @Test
    fun rejectsMalformedDigest() = withTempFile("hello") { file ->
        assertFalse(ModelIntegrity.matches(file, 5L, "not-a-sha256"))
    }

    @Test
    fun rejectsMissingModelFile() {
        val file = File.createTempFile("jarvis-model-missing-", ".bin")
        file.delete()
        assertFalse(ModelIntegrity.matches(file, 5L, helloSha256))
    }
}
