package com.domainsentinel.app

import androidx.lifecycle.ViewModelStore
import com.domainsentinel.network.DomainItem
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.isActive
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class SentinelViewModelTest {
    private lateinit var mainDispatcher: TestDispatcher
    private lateinit var store: ViewModelStore

    @Before
    fun setUp() {
        mainDispatcher = StandardTestDispatcher()
        Dispatchers.setMain(mainDispatcher)
        store = ViewModelStore()
    }

    @After
    fun tearDown() {
        store.clear()
        Dispatchers.resetMain()
    }

    private class FakeRepository : DomainRepository {
        var healthCalls = 0
        var domainsCalls = 0
        var addCalls = 0
        var healthHandler: suspend (String) -> String = { "ok" }
        var domainsHandler: suspend (String) -> List<DomainItem> = {
            listOf(DomainItem(7, "example.com", 5.0))
        }
        var addHandler: suspend (String, String, Double?) -> DomainItem = { _, name, price ->
            DomainItem(8, name, price)
        }

        override suspend fun health(baseUrl: String): String {
            healthCalls += 1
            return healthHandler(baseUrl)
        }

        override suspend fun domains(baseUrl: String): List<DomainItem> {
            domainsCalls += 1
            return domainsHandler(baseUrl)
        }

        override suspend fun addDomain(
            baseUrl: String,
            name: String,
            askingPrice: Double?
        ): DomainItem {
            addCalls += 1
            return addHandler(baseUrl, name, askingPrice)
        }
    }

    private fun createViewModel(
        repository: FakeRepository = FakeRepository(),
        initialUrl: String = "https://sentinel.example",
        onSaved: (String) -> Unit = {}
    ): SentinelViewModel {
        val viewModel = SentinelViewModel(repository, initialUrl, onSaved)
        store.put("sentinel", viewModel)
        return viewModel
    }

    @Test
    fun refreshLoadsPortfolioAndPersistsSuccessfulEndpoint() = runTest(mainDispatcher) {
        val repository = FakeRepository()
        var savedUrl: String? = null
        val viewModel = createViewModel(repository, onSaved = { savedUrl = it })

        viewModel.refresh()
        advanceUntilIdle()

        assertEquals(1, repository.healthCalls)
        assertEquals(1, repository.domainsCalls)
        assertEquals(listOf("example.com"), viewModel.uiState.value.domains.map { it.name })
        assertEquals(ConnectionStatus.ONLINE_PAPER, viewModel.uiState.value.connectionStatus)
        assertFalse(viewModel.uiState.value.isLoading)
        assertNull(viewModel.uiState.value.error)
        assertEquals("https://sentinel.example", savedUrl)
    }

    @Test
    fun refreshRejectsNonHttpsEndpointWithoutCallingRepository() = runTest(mainDispatcher) {
        val repository = FakeRepository()
        val viewModel = createViewModel(repository, initialUrl = "http://sentinel.example")

        viewModel.refresh()
        advanceUntilIdle()

        assertEquals(0, repository.healthCalls)
        assertEquals(0, repository.domainsCalls)
        assertEquals(ConnectionStatus.OFFLINE, viewModel.uiState.value.connectionStatus)
        assertEquals(SentinelError.HTTPS_REQUIRED, viewModel.uiState.value.error)
        assertFalse(viewModel.uiState.value.isLoading)
    }

    @Test
    fun refreshMapsRepositoryFailureToConnectionError() = runTest(mainDispatcher) {
        val repository = FakeRepository().apply {
            healthHandler = { throw IllegalStateException("private transport detail") }
        }
        val viewModel = createViewModel(repository)

        viewModel.refresh()
        advanceUntilIdle()

        assertEquals(0, repository.domainsCalls)
        assertEquals(ConnectionStatus.OFFLINE, viewModel.uiState.value.connectionStatus)
        assertEquals(SentinelError.CONNECTION_FAILED, viewModel.uiState.value.error)
        assertFalse(viewModel.uiState.value.isLoading)
    }

    @Test
    fun addRejectsBlankDomainWithoutNetworkCall() = runTest(mainDispatcher) {
        val repository = FakeRepository()
        val viewModel = createViewModel(repository)

        viewModel.addDomain("   ", "")
        advanceUntilIdle()

        assertEquals(0, repository.addCalls)
        assertEquals(SentinelError.DOMAIN_REQUIRED, viewModel.uiState.value.error)
        assertFalse(viewModel.uiState.value.isLoading)
    }

    @Test
    fun addRejectsMalformedNegativeAndNonFinitePrices() = runTest(mainDispatcher) {
        val repository = FakeRepository()
        val viewModel = createViewModel(repository)

        listOf("not-a-number", "-0.01", "NaN", "Infinity", "-Infinity").forEach { price ->
            viewModel.addDomain("sample.com", price)
            advanceUntilIdle()
            assertEquals("price=$price", SentinelError.INVALID_PRICE, viewModel.uiState.value.error)
            assertFalse(viewModel.uiState.value.isLoading)
        }

        assertEquals(0, repository.addCalls)
    }

    @Test
    fun addPersistsEndpointAndAddsCreatedRecord() = runTest(mainDispatcher) {
        val repository = FakeRepository()
        var savedUrl: String? = null
        val viewModel = createViewModel(repository, onSaved = { savedUrl = it })

        viewModel.addDomain("sample.com", "12.50")
        advanceUntilIdle()

        assertEquals(1, repository.addCalls)
        assertEquals("https://sentinel.example", savedUrl)
        assertEquals(listOf("sample.com"), viewModel.uiState.value.domains.map { it.name })
        assertEquals(12.50, viewModel.uiState.value.domains.single().askingPrice!!, 0.001)
        assertEquals(ConnectionStatus.ONLINE_PAPER, viewModel.uiState.value.connectionStatus)
        assertFalse(viewModel.uiState.value.isLoading)
        assertNull(viewModel.uiState.value.error)
    }

    @Test
    fun addMapsRepositoryFailureToSafeUiError() = runTest(mainDispatcher) {
        val repository = FakeRepository().apply {
            addHandler = { _, _, _ -> throw IllegalStateException("sensitive server response") }
        }
        val viewModel = createViewModel(repository)

        viewModel.addDomain("sample.com", "")
        advanceUntilIdle()

        assertEquals(SentinelError.ADD_FAILED, viewModel.uiState.value.error)
        assertFalse(viewModel.uiState.value.isLoading)
        assertTrue(viewModel.uiState.value.domains.isEmpty())
    }

    @Test
    fun changingEndpointCancelsRefreshAndClearsPreviousEndpointData() = runTest(mainDispatcher) {
        val repository = FakeRepository()
        var blockDomains = false
        var cancellationObserved = false
        repository.domainsHandler = {
            if (blockDomains) {
                try {
                    awaitCancellation()
                } finally {
                    cancellationObserved = !currentCoroutineContext().isActive
                }
            }
            listOf(DomainItem(7, "example.com", 5.0))
        }
        val viewModel = createViewModel(repository)

        viewModel.refresh()
        advanceUntilIdle()
        assertEquals(listOf("example.com"), viewModel.uiState.value.domains.map { it.name })

        blockDomains = true
        viewModel.refresh()
        runCurrent()
        assertTrue(viewModel.uiState.value.isLoading)

        viewModel.setApiUrl("https://other.example")
        runCurrent()

        assertTrue(cancellationObserved)
        assertEquals("https://other.example", viewModel.uiState.value.apiUrl)
        assertTrue(viewModel.uiState.value.domains.isEmpty())
        assertEquals(ConnectionStatus.NOT_CONNECTED, viewModel.uiState.value.connectionStatus)
        assertFalse(viewModel.uiState.value.isLoading)
        assertNull(viewModel.uiState.value.error)
    }

    @Test
    fun cancellationIsNotConvertedIntoConnectionFailure() = runTest(mainDispatcher) {
        val repository = FakeRepository().apply {
            healthHandler = { throw CancellationException("test cancellation") }
        }
        val viewModel = createViewModel(repository)

        viewModel.refresh()
        advanceUntilIdle()

        assertNull(viewModel.uiState.value.error)
        assertFalse(viewModel.uiState.value.isLoading)
        assertEquals(ConnectionStatus.NOT_CONNECTED, viewModel.uiState.value.connectionStatus)
    }
}
