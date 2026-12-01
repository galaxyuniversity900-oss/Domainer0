package com.domainsentinel.app

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.domainsentinel.network.DomainItem
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class ConnectionStatus { NOT_CONNECTED, OFFLINE, ONLINE_PAPER, RESPONSE_RECEIVED }
enum class SentinelError { HTTPS_REQUIRED, CONNECTION_FAILED, DOMAIN_REQUIRED, INVALID_PRICE, ADD_FAILED }

data class SentinelUiState(
    val apiUrl: String = "",
    val connectionStatus: ConnectionStatus = ConnectionStatus.NOT_CONNECTED,
    val domains: List<DomainItem> = emptyList(),
    val isLoading: Boolean = false,
    val error: SentinelError? = null
)

class SentinelViewModel(
    private val repository: DomainRepository,
    initialUrl: String,
    private val onApiUrlSaved: (String) -> Unit
) : ViewModel() {
    private val _uiState = MutableStateFlow(SentinelUiState(apiUrl = initialUrl))
    val uiState = _uiState.asStateFlow()
    private var activeRequest: Job? = null

    fun setApiUrl(value: String) {
        if (_uiState.value.apiUrl == value) return
        activeRequest?.cancel()
        activeRequest = null
        _uiState.update {
            it.copy(
                apiUrl = value,
                connectionStatus = ConnectionStatus.NOT_CONNECTED,
                domains = emptyList(),
                isLoading = false,
                error = null
            )
        }
    }

    fun refresh() {
        activeRequest?.cancel()
        activeRequest = viewModelScope.launch { refreshNow() }
    }

    fun addDomain(name: String, askingPriceText: String) {
        activeRequest?.cancel()
        activeRequest = viewModelScope.launch {
            val current = _uiState.value
            if (name.isBlank()) {
                _uiState.update { it.copy(error = SentinelError.DOMAIN_REQUIRED) }
                return@launch
            }
            if (name.trim().length < 3) {
                _uiState.update { it.copy(error = SentinelError.ADD_FAILED) }
                return@launch
            }
            val askingPrice = askingPriceText.trim().takeIf(String::isNotEmpty)?.toDoubleOrNull()
            if (askingPriceText.isNotBlank() &&
                (askingPrice == null || !askingPrice.isFinite() || askingPrice < 0.0)
            ) {
                _uiState.update { it.copy(error = SentinelError.INVALID_PRICE) }
                return@launch
            }
            if (!current.apiUrl.startsWith("https://")) {
                _uiState.update { it.copy(error = SentinelError.HTTPS_REQUIRED) }
                return@launch
            }

            _uiState.update { it.copy(isLoading = true, error = null) }
            try {
                val created = repository.addDomain(current.apiUrl, name.trim(), askingPrice)
                onApiUrlSaved(current.apiUrl)
                _uiState.update { state ->
                    state.copy(
                        connectionStatus = ConnectionStatus.ONLINE_PAPER,
                        domains = state.domains.filterNot { it.id == created.id } + created,
                        isLoading = false,
                        error = null
                    )
                }
            } catch (cancelled: CancellationException) {
                if (activeRequest === currentCoroutineContext()[Job]) {
                    _uiState.update { it.copy(isLoading = false) }
                }
                throw cancelled
            } catch (_: Exception) {
                _uiState.update { it.copy(isLoading = false, error = SentinelError.ADD_FAILED) }
            }
        }
    }

    private suspend fun refreshNow() {
        val url = _uiState.value.apiUrl
        if (!url.startsWith("https://")) {
            _uiState.update {
                it.copy(
                    connectionStatus = ConnectionStatus.OFFLINE,
                    isLoading = false,
                    error = SentinelError.HTTPS_REQUIRED
                )
            }
            return
        }

        _uiState.update { it.copy(isLoading = true, error = null) }
        try {
            val health = repository.health(url)
            val domains = repository.domains(url)
            onApiUrlSaved(url)
            _uiState.update {
                it.copy(
                    connectionStatus = if (health == "ok") {
                        ConnectionStatus.ONLINE_PAPER
                    } else {
                        ConnectionStatus.RESPONSE_RECEIVED
                    },
                    domains = domains,
                    isLoading = false,
                    error = null
                )
            }
        } catch (cancelled: CancellationException) {
            if (activeRequest === currentCoroutineContext()[Job]) {
                _uiState.update { it.copy(isLoading = false) }
            }
            throw cancelled
        } catch (_: Exception) {
            _uiState.update {
                it.copy(
                    connectionStatus = ConnectionStatus.OFFLINE,
                    isLoading = false,
                    error = SentinelError.CONNECTION_FAILED
                )
            }
        }
    }
}

class SentinelViewModelFactory(
    private val repository: DomainRepository,
    private val initialUrl: String,
    private val onApiUrlSaved: (String) -> Unit
) : ViewModelProvider.Factory {
    @Suppress("UNCHECKED_CAST")
    override fun <T : ViewModel> create(modelClass: Class<T>): T {
        if (!modelClass.isAssignableFrom(SentinelViewModel::class.java)) {
            throw IllegalArgumentException("Unsupported ViewModel class: ${modelClass.name}")
        }
        return SentinelViewModel(repository, initialUrl, onApiUrlSaved) as T
    }
}
