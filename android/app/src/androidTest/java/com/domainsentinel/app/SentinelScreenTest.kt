package com.domainsentinel.app

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import com.domainsentinel.network.DomainItem
import org.junit.Rule
import org.junit.Test

class SentinelScreenTest {
    @get:Rule
    val compose = createComposeRule()

    private class FakeDomainRepository : DomainRepository {
        private val records = mutableListOf(DomainItem(7, "example.com", 5.0))

        override suspend fun health(baseUrl: String) = "ok"
        override suspend fun domains(baseUrl: String) = records.toList()
        override suspend fun addDomain(
            baseUrl: String,
            name: String,
            askingPrice: Double?
        ): DomainItem {
            val item = DomainItem(records.size + 8, name, askingPrice)
            records.add(item)
            return item
        }
    }

    private fun viewModel() = SentinelViewModel(
        repository = FakeDomainRepository(),
        initialUrl = "https://sentinel.example",
        onApiUrlSaved = {}
    )

    @Test
    fun dashboardShowsPaperOnlyAndLoadsDomainAfterRefresh() {
        compose.setContent { SentinelScreen(viewModel()) }

        compose.onNodeWithText("PAPER ONLY").assertIsDisplayed()
        compose.onNodeWithText("Connect / Refresh").performClick()
        compose.waitUntil(timeoutMillis = 5_000) {
            compose.onAllNodes(androidx.compose.ui.test.hasText("example.com"))
                .fetchSemanticsNodes().isNotEmpty()
        }
        compose.onNodeWithText("example.com").assertIsDisplayed()
    }

    @Test
    fun addDomainDialogRejectsBlankName() {
        compose.setContent { SentinelScreen(viewModel()) }

        compose.onNodeWithText("＋ DOMAIN").performClick()
        compose.onNodeWithText("Add domain").assertIsDisplayed()
        compose.onNodeWithText("Save").performClick()
        compose.onNodeWithText("Enter a domain name.").assertIsDisplayed()
    }

    @Test
    fun addDomainDialogSubmitsAndDisplaysNewDomain() {
        compose.setContent { SentinelScreen(viewModel()) }

        compose.onNodeWithText("＋ DOMAIN").performClick()
        compose.onNodeWithText("example.com").performTextInput("sample.com")
        compose.onNodeWithText("Save").performClick()
        compose.waitUntil(timeoutMillis = 5_000) {
            compose.onAllNodes(androidx.compose.ui.test.hasText("sample.com"))
                .fetchSemanticsNodes().isNotEmpty()
        }
        compose.onNodeWithText("sample.com").assertIsDisplayed()
    }
}
