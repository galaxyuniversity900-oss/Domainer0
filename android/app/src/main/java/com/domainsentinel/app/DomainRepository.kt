package com.domainsentinel.app

import com.domainsentinel.network.DomainItem
import com.domainsentinel.network.SentinelApi

interface DomainRepository {
    suspend fun health(baseUrl: String): String
    suspend fun domains(baseUrl: String): List<DomainItem>
    suspend fun addDomain(baseUrl: String, name: String, askingPrice: Double?): DomainItem
}

class HttpDomainRepository : DomainRepository {
    override suspend fun health(baseUrl: String): String =
        SentinelApi(baseUrl).health()

    override suspend fun domains(baseUrl: String): List<DomainItem> =
        SentinelApi(baseUrl).domains()

    override suspend fun addDomain(
        baseUrl: String,
        name: String,
        askingPrice: Double?
    ): DomainItem = SentinelApi(baseUrl).addDomain(name, askingPrice)
}
