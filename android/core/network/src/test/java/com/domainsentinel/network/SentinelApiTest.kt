package com.domainsentinel.network

import kotlinx.coroutines.runBlocking
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Before
import org.junit.Test
import org.json.JSONObject
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.SSLSocketFactory

class SentinelApiTest {
    private lateinit var server: MockWebServer
    private lateinit var api: SentinelApi
    private lateinit var originalSocketFactory: SSLSocketFactory

    @Before
    fun setUp() {
        val certificate = HeldCertificate.Builder()
            .addSubjectAlternativeName("localhost")
            .addSubjectAlternativeName("127.0.0.1")
            .build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val clientTls = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        originalSocketFactory = HttpsURLConnection.getDefaultSSLSocketFactory()
        HttpsURLConnection.setDefaultSSLSocketFactory(clientTls.sslSocketFactory())
        server = MockWebServer()
        server.useHttps(serverTls.sslSocketFactory(), false)
        server.start()
        api = SentinelApi(server.url("/").toString())
    }

    @After
    fun tearDown() {
        server.shutdown()
        HttpsURLConnection.setDefaultSSLSocketFactory(originalSocketFactory)
    }

    @Test
    fun healthReadsStatusFromResponse() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"status":"ok"}"""))
        assertEquals("ok", api.health())
        assertEquals("/health", server.takeRequest().path)
    }

    @Test
    fun domainsMapsNullableAskingPrice() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(200)
            .setBody("""[{"id":7,"name":"example.com","asking_price_usd":null}]"""))
        val result = api.domains()
        assertEquals(1, result.size)
        assertEquals(7, result.single().id)
        assertEquals("example.com", result.single().name)
        assertNull(result.single().askingPrice)
        assertEquals("/domains", server.takeRequest().path)
    }

    @Test
    fun addDomainSendsNameAndAskingPrice() = runBlocking {
        server.enqueue(MockResponse().setResponseCode(201)
            .setBody("""{"id":8,"name":"sample.com","asking_price_usd":5.0}"""))
        val result = api.addDomain("sample.com", 5.0)
        val request = server.takeRequest()
        assertEquals("sample.com", result.name)
        assertEquals(5.0, result.askingPrice!!, 0.0)
        assertEquals("POST", request.method)
        assertEquals("/domains", request.path)
        val payload = JSONObject(request.body.readUtf8())
        assertEquals("sample.com", payload.getString("name"))
        assertEquals(5.0, payload.getDouble("asking_price_usd"), 0.0)
    }

    @Test
    fun nonSuccessfulResponseThrowsApiException() {
        server.enqueue(MockResponse().setResponseCode(503).setBody("""{"detail":"unavailable"}"""))
        val error = assertThrows(ApiException::class.java) { runBlocking { api.health() } }
        assertEquals(503, error.statusCode)
    }

    @Test
    fun rejectsNonHttpsEndpointBeforeOpeningConnection() {
        val error = assertThrows(IllegalArgumentException::class.java) {
            runBlocking { SentinelApi("http://localhost:8000").health() }
        }
        assertEquals("API endpoint must use HTTPS.", error.message)
    }
}
