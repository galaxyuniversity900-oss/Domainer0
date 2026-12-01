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
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.domainsentinel.network.DomainItem
import com.domainsentinel.network.SentinelApi
import java.util.Locale
import kotlinx.coroutines.launch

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
                    initialUrl = prefs.getString("api_url", "") ?: "",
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
    var connected by remember { mutableStateOf("") }
    var domains by remember { mutableStateOf<List<DomainItem>>(emptyList()) }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }
    var showAdd by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    val notConnected = stringResource(R.string.not_connected)
    val offline = stringResource(R.string.offline)
    val onlinePaper = stringResource(R.string.api_online_paper)
    val apiResponseReceived = stringResource(R.string.api_response_received)
    val connectionFailed = stringResource(R.string.connection_failed)
    val useHttps = stringResource(R.string.use_https)
    if (connected.isEmpty()) connected = notConnected

    suspend fun refresh() {
        loading = true
        error = null
        try {
            require(apiUrl.startsWith("https://")) { useHttps }
            val api = SentinelApi(apiUrl)
            connected = if (api.health() == "ok") onlinePaper else apiResponseReceived
            domains = api.domains()
            saveUrl(apiUrl)
        } catch (_: Exception) {
            connected = offline
            error = connectionFailed
        } finally {
            loading = false
        }
    }

    Scaffold(topBar = {
        TopAppBar(title = {
            Column {
                Text(stringResource(R.string.app_name), style = MaterialTheme.typography.titleLarge)
                Text(stringResource(R.string.app_subtitle), style = MaterialTheme.typography.labelSmall)
            }
        }, actions = {
            TextButton(onClick = { showAdd = true }) { Text(stringResource(R.string.add_domain_action)) }
        })
    }) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Card {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(stringResource(R.string.api_connection), style = MaterialTheme.typography.labelMedium)
                    OutlinedTextField(
                        value = apiUrl,
                        onValueChange = { apiUrl = it },
                        modifier = Modifier.fillMaxWidth(),
                        singleLine = true,
                        label = { Text(stringResource(R.string.https_server_url)) }
                    )
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Text(connected, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodySmall)
                        Button(onClick = { scope.launch { refresh() } }, enabled = !loading) {
                            Text(stringResource(if (loading) R.string.checking else R.string.connect_refresh))
                        }
                    }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                MetricCard(stringResource(R.string.portfolio), domains.size.toString(), Modifier.weight(1f))
                MetricCard(stringResource(R.string.execution), stringResource(R.string.paper_only), Modifier.weight(1f))
            }
            error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
            Text(stringResource(R.string.your_domains), style = MaterialTheme.typography.titleMedium)
            if (domains.isEmpty() && !loading) Text(stringResource(R.string.no_domains))
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(domains, key = { it.id }) { item ->
                    Card {
                        Row(
                            Modifier.fillMaxWidth().padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text(item.name, style = MaterialTheme.typography.titleMedium)
                                Text(
                                    item.askingPrice?.let {
                                        String.format(Locale.getDefault(), stringResource(R.string.asking_price_format), it)
                                    } ?: stringResource(R.string.no_asking_price),
                                    style = MaterialTheme.typography.bodySmall
                                )
                            }
                            Text(
                                stringResource(R.string.research),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.secondary
                            )
                        }
                    }
                }
            }
        }
    }

    if (showAdd) {
        var name by remember { mutableStateOf("") }
        var price by remember { mutableStateOf("") }
        val domainRequired = stringResource(R.string.domain_name_required)
        val invalidPrice = stringResource(R.string.invalid_price)
        val couldNotAdd = stringResource(R.string.could_not_add)

        AlertDialog(
            onDismissRequest = { showAdd = false },
            title = { Text(stringResource(R.string.add_domain_title)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = name,
                        onValueChange = { name = it },
                        label = { Text(stringResource(R.string.domain_example)) },
                        singleLine = true
                    )
                    OutlinedTextField(
                        value = price,
                        onValueChange = { price = it },
                        label = { Text(stringResource(R.string.asking_price_optional)) },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                        singleLine = true
                    )
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    scope.launch {
                        try {
                            require(name.isNotBlank()) { domainRequired }
                            val parsedPrice = price.trim().takeIf { it.isNotEmpty() }?.toDoubleOrNull()
                            require(price.isBlank() || (parsedPrice != null && parsedPrice >= 0.0)) { invalidPrice }
                            require(apiUrl.startsWith("https://")) { useHttps }
                            SentinelApi(apiUrl).addDomain(name.trim(), parsedPrice)
                            showAdd = false
                            refresh()
                        } catch (e: IllegalArgumentException) {
                            error = e.message ?: couldNotAdd
                        } catch (_: Exception) {
                            error = couldNotAdd
                        }
                    }
                }) { Text(stringResource(R.string.save)) }
            },
            dismissButton = {
                TextButton(onClick = { showAdd = false }) { Text(stringResource(R.string.cancel)) }
            }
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
