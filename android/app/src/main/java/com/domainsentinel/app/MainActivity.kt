package com.domainsentinel.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class DomainItem(val id: Int, val name: String, val askingPrice: Double?)

class SentinelApi(private val baseUrl: String) {
    private fun request(path: String, method: String = "GET", body: String? = null): String {
        val connection = URL(baseUrl.trimEnd('/') + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 8000
            connection.readTimeout = 10000
            connection.setRequestProperty("Accept", "application/json")
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val response = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code !in 200..299) error("API returned HTTP $code: $response")
            return response
        } finally { connection.disconnect() }
    }

    suspend fun health(): String = withContext(Dispatchers.IO) {
        JSONObject(request("/health")).optString("status", "unknown")
    }

    suspend fun domains(): List<DomainItem> = withContext(Dispatchers.IO) {
        val array = JSONArray(request("/domains"))
        (0 until array.length()).map { index ->
            val item = array.getJSONObject(index)
            DomainItem(item.optInt("id"), item.getString("name"),
                if (item.isNull("asking_price_usd")) null else item.getDouble("asking_price_usd"))
        }
    }

    suspend fun addDomain(name: String, price: Double?): DomainItem = withContext(Dispatchers.IO) {
        val payload = JSONObject().put("name", name)
        if (price != null) payload.put("asking_price_usd", price)
        val item = JSONObject(request("/domains", "POST", payload.toString()))
        DomainItem(item.optInt("id"), item.getString("name"),
            if (item.isNull("asking_price_usd")) null else item.getDouble("asking_price_usd"))
    }
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("sentinel", MODE_PRIVATE)
        setContent {
            MaterialTheme(colorScheme = lightColorScheme(
                primary = androidx.compose.ui.graphics.Color(0xFF173B35),
                secondary = androidx.compose.ui.graphics.Color(0xFFB38A52),
                background = androidx.compose.ui.graphics.Color(0xFFF5F3EE)
            )) {
                SentinelScreen(
                    initialUrl = prefs.getString("api_url", "https://your-server.example") ?: "",
                    saveUrl = { prefs.edit().putString("api_url", it).apply() }
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SentinelScreen(initialUrl: String, saveUrl: (String) -> Unit) {
    var apiUrl by remember { mutableStateOf(initialUrl) }
    var connected by remember { mutableStateOf("Not connected") }
    var domains by remember { mutableStateOf<List<DomainItem>>(emptyList()) }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }
    var showAdd by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    suspend fun refresh() {
        loading = true
        error = null
        try {
            require(apiUrl.startsWith("https://")) { "Use an HTTPS API endpoint. Plain HTTP is disabled." }
            val api = SentinelApi(apiUrl)
            connected = if (api.health() == "ok") "API online · PAPER MODE" else "API response received"
            domains = api.domains()
            saveUrl(apiUrl)
        } catch (e: Exception) {
            connected = "Offline"
            error = e.message ?: "Connection failed"
        } finally { loading = false }
    }

    Scaffold(topBar = {
        TopAppBar(title = { Column {
            Text("DOMAIN SENTINEL", style = MaterialTheme.typography.titleLarge)
            Text("Domain portfolio intelligence", style = MaterialTheme.typography.labelSmall)
        } }, actions = {
            TextButton(onClick = { showAdd = true }) { Text("＋ DOMAIN") }
        })
    }) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(18.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Card {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("API CONNECTION", style = MaterialTheme.typography.labelMedium)
                    OutlinedTextField(apiUrl, { apiUrl = it }, modifier = Modifier.fillMaxWidth(),
                        singleLine = true, label = { Text("HTTPS server URL") })
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text(connected, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodySmall)
                        Button(onClick = { scope.launch { refresh() } }, enabled = !loading) {
                            Text(if (loading) "Checking…" else "Connect / Refresh")
                        }
                    }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                MetricCard("PORTFOLIO", domains.size.toString(), Modifier.weight(1f))
                MetricCard("EXECUTION", "PAPER ONLY", Modifier.weight(1f))
            }
            error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
            Text("YOUR DOMAINS", style = MaterialTheme.typography.titleMedium)
            if (domains.isEmpty() && !loading) Text("No domains loaded. Connect to your DOMAIN SENTINEL API.")
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(domains, key = { it.id }) { item ->
                    Card {
                        Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(item.name, style = MaterialTheme.typography.titleMedium)
                                Text(item.askingPrice?.let { "Asking price: " + String.format("$%.2f", it) } ?: "No asking price set",
                                    style = MaterialTheme.typography.bodySmall)
                            }
                            Text("RESEARCH", style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.secondary)
                        }
                    }
                }
            }
        }
    }

    if (showAdd) {
        var name by remember { mutableStateOf("") }
        var price by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = { showAdd = false },
            title = { Text("Add domain") },
            text = { Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(name, { name = it }, label = { Text("example.com") }, singleLine = true)
                OutlinedTextField(price, { price = it }, label = { Text("Asking price (USD, optional)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal), singleLine = true)
            } },
            confirmButton = {
                TextButton(onClick = {
                    scope.launch {
                        try {
                            require(apiUrl.startsWith("https://")) { "Use HTTPS." }
                            SentinelApi(apiUrl).addDomain(name.trim(), price.trim().takeIf { it.isNotEmpty() }?.toDouble())
                            showAdd = false
                            refresh()
                        } catch (e: Exception) { error = e.message ?: "Could not add domain" }
                    }
                }) { Text("Save") }
            },
            dismissButton = { TextButton(onClick = { showAdd = false }) { Text("Cancel") } }
        )
    }
}

@Composable
private fun MetricCard(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier = modifier) {
        Column(Modifier.padding(14.dp)) {
            Text(label, style = MaterialTheme.typography.labelSmall)
            Text(value, style = MaterialTheme.typography.titleMedium)
        }
    }
}
