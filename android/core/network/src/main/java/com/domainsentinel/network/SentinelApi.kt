package com.domainsentinel.network

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class DomainItem(val id: Int, val name: String, val askingPrice: Double?)

class SentinelApi(private val baseUrl: String) {
    private fun request(path: String, method: String = "GET", body: String? = null): String {
        require(baseUrl.startsWith("https://")) { "API endpoint must use HTTPS." }
        val connection = URL(baseUrl.trimEnd('/') + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 8_000
            connection.readTimeout = 10_000
            connection.setRequestProperty("Accept", "application/json")
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val response = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code !in 200..299) throw ApiException(code, response)
            return response
        } finally {
            connection.disconnect()
        }
    }

    suspend fun health(): String = withContext(Dispatchers.IO) {
        JSONObject(request("/health")).optString("status", "unknown")
    }

    suspend fun domains(): List<DomainItem> = withContext(Dispatchers.IO) {
        val array = JSONArray(request("/domains"))
        buildList(array.length()) {
            for (index in 0 until array.length()) add(array.getJSONObject(index).toDomainItem())
        }
    }

    suspend fun addDomain(name: String, price: Double?): DomainItem = withContext(Dispatchers.IO) {
        require(name.isNotBlank()) { "Domain name must not be blank." }
        require(price == null || price >= 0.0) { "Asking price must not be negative." }
        val payload = JSONObject().put("name", name.trim())
        if (price != null) payload.put("asking_price_usd", price)
        JSONObject(request("/domains", "POST", payload.toString())).toDomainItem()
    }

    private fun JSONObject.toDomainItem() = DomainItem(
        id = optInt("id"),
        name = getString("name"),
        askingPrice = if (isNull("asking_price_usd")) null else getDouble("asking_price_usd")
    )
}

class ApiException(val statusCode: Int, responseBody: String) :
    IllegalStateException("API returned HTTP $statusCode: $responseBody")
