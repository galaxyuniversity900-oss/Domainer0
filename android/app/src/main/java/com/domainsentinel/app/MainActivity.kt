package com.domainsentinel.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.domainsentinel.network.DomainItem
import java.util.Locale

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("sentinel", MODE_PRIVATE)
        val viewModel = ViewModelProvider(
            this,
            SentinelViewModelFactory(
                repository = HttpDomainRepository(),
                initialUrl = prefs.getString("api_url", "") ?: "",
                onApiUrlSaved = { url ->
                    prefs.edit().putString("api_url", url).apply()
                }
            )
        )[SentinelViewModel::class.java]

        setContent {
            MaterialTheme(
                colorScheme = lightColorScheme(
                    primary = androidx.compose.ui.graphics.Color(0xFF173B35),
                    secondary = androidx.compose.ui.graphics.Color(0xFFB38A52),
                    background = androidx.compose.ui.graphics.Color(0xFFF5F3EE)
                )
            ) {
                SentinelScreen(viewModel)
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun SentinelScreen(viewModel: SentinelViewModel) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    var showAdd by remember { mutableStateOf(false) }
    var newDomain by remember { mutableStateOf("") }
    var askingPrice by remember { mutableStateOf("") }

    Scaffold(topBar = {
        TopAppBar(
            title = {
                Column {
                    Text(stringResource(R.string.app_name), style = MaterialTheme.typography.titleLarge)
                    Text(stringResource(R.string.app_subtitle), style = MaterialTheme.typography.labelSmall)
                }
            },
            actions = {
                TextButton(onClick = {
                    newDomain = ""
                    askingPrice = ""
                    showAdd = true
                }) {
                    Text(stringResource(R.string.add_domain_action))
                }
            }
        )
    }) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Card {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(stringResource(R.string.api_connection), style = MaterialTheme.typography.labelMedium)
                    OutlinedTextField(
                        value = state.apiUrl,
                        onValueChange = viewModel::setApiUrl,
                        modifier = Modifier.fillMaxWidth(),
                        singleLine = true,
                        label = { Text(stringResource(R.string.https_server_url)) }
                    )
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Text(
                            stringResource(
                                when (state.connectionStatus) {
                                    ConnectionStatus.NOT_CONNECTED -> R.string.not_connected
                                    ConnectionStatus.OFFLINE -> R.string.offline
                                    ConnectionStatus.ONLINE_PAPER -> R.string.api_online_paper
                                    ConnectionStatus.RESPONSE_RECEIVED -> R.string.api_response_received
                                }
                            ),
                            modifier = Modifier.weight(1f),
                            style = MaterialTheme.typography.bodySmall
                        )
                        Button(onClick = viewModel::refresh, enabled = !state.isLoading) {
                            Text(stringResource(if (state.isLoading) R.string.checking else R.string.connect_refresh))
                        }
                    }
                }
            }
            Row(
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                MetricCard(stringResource(R.string.portfolio), state.domains.size.toString(), Modifier.weight(1f))
                MetricCard(stringResource(R.string.execution), stringResource(R.string.paper_only), Modifier.weight(1f))
            }
            state.error?.let { error ->
                Text(
                    stringResource(
                        when (error) {
                            SentinelError.HTTPS_REQUIRED -> R.string.use_https
                            SentinelError.CONNECTION_FAILED -> R.string.connection_failed
                            SentinelError.DOMAIN_REQUIRED -> R.string.domain_name_required
                            SentinelError.INVALID_PRICE -> R.string.invalid_price
                            SentinelError.ADD_FAILED -> R.string.could_not_add
                        }
                    ),
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodySmall
                )
            }
            Text(stringResource(R.string.your_domains), style = MaterialTheme.typography.titleMedium)
            if (state.domains.isEmpty() && !state.isLoading) {
                Text(stringResource(R.string.no_domains))
            }
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(state.domains, key = { it.id }) { item ->
                    DomainCard(item)
                }
            }
        }
    }

    if (showAdd) {
        AlertDialog(
            onDismissRequest = { showAdd = false },
            title = { Text(stringResource(R.string.add_domain_title)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = newDomain,
                        onValueChange = { newDomain = it },
                        label = { Text(stringResource(R.string.domain_example)) },
                        singleLine = true
                    )
                    OutlinedTextField(
                        value = askingPrice,
                        onValueChange = { askingPrice = it },
                        label = { Text(stringResource(R.string.asking_price_optional)) },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                        singleLine = true
                    )
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        viewModel.addDomain(newDomain, askingPrice)
                        if (newDomain.isNotBlank() &&
                            (askingPrice.isBlank() || askingPrice.toDoubleOrNull()?.let { it.isFinite() && it >= 0.0 } == true) &&
                            newDomain.trim().length >= 3 &&
                            state.apiUrl.startsWith("https://")
                        ) {
                            showAdd = false
                        }
                    },
                    enabled = !state.isLoading
                ) {
                    Text(stringResource(R.string.save))
                }
            },
            dismissButton = {
                TextButton(onClick = { showAdd = false }) {
                    Text(stringResource(R.string.cancel))
                }
            }
        )
    }
}

@Composable
private fun DomainCard(item: DomainItem) {
    Card {
        Row(
            Modifier.fillMaxWidth().padding(14.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(Modifier.weight(1f)) {
                Text(item.name, style = MaterialTheme.typography.titleMedium)
                Text(
                    item.askingPrice?.let {
                        String.format(
                            Locale.getDefault(),
                            stringResource(R.string.asking_price_format),
                            it
                        )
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

@Composable
private fun MetricCard(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier = modifier) {
        Column(Modifier.padding(14.dp)) {
            Text(label, style = MaterialTheme.typography.labelSmall)
            Text(value, style = MaterialTheme.typography.titleMedium)
        }
    }
}
