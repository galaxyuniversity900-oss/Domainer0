using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace DomainSentinel;

public sealed record DomainItem(int Id, string Name, double? AskingPriceUsd);

public sealed class ApiClient : IDisposable
{
    private readonly HttpClient _http;
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web);

    public ApiClient(string baseUrl)
    {
        if (!Uri.TryCreate(baseUrl, UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps)
            throw new ArgumentException("The API endpoint must be a valid HTTPS URL.", nameof(baseUrl));
        _http = new HttpClient { BaseAddress = new Uri(baseUrl.TrimEnd('/') + "/"), Timeout = TimeSpan.FromSeconds(12) };
    }

    public async Task<bool> HealthAsync(CancellationToken cancellationToken = default)
    {
        using var response = await _http.GetAsync("health", cancellationToken);
        response.EnsureSuccessStatusCode();
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync(cancellationToken));
        return json.RootElement.TryGetProperty("status", out var status) && status.GetString() == "ok";
    }

    public async Task<IReadOnlyList<DomainItem>> GetDomainsAsync(CancellationToken cancellationToken = default)
    {
        using var response = await _http.GetAsync("domains", cancellationToken);
        response.EnsureSuccessStatusCode();
        var rows = await response.Content.ReadFromJsonAsync<List<DomainDto>>(JsonOptions, cancellationToken);
        return (rows ?? []).Select(x => new DomainItem(x.Id, x.Name, x.AskingPriceUsd)).ToArray();
    }

    public async Task AddDomainAsync(string name, double? askingPrice, CancellationToken cancellationToken = default)
    {
        using var response = await _http.PostAsJsonAsync("domains",
            new { name, asking_price_usd = askingPrice }, JsonOptions, cancellationToken);
        response.EnsureSuccessStatusCode();
    }

    public void Dispose() => _http.Dispose();

    private sealed record DomainDto(int Id, string Name, [property: JsonPropertyName("asking_price_usd")] double? AskingPriceUsd);
}
