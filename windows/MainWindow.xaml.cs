using System.Collections.ObjectModel;
using System.IO;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;

namespace DomainSentinel;

public partial class MainWindow : Window
{
    private readonly ObservableCollection<DomainItem> _domains = [];
    private static readonly string SettingsPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
        "DomainSentinel", "settings.json");

    public MainWindow()
    {
        InitializeComponent();
        DomainsGrid.ItemsSource = _domains;
        try
        {
            if (File.Exists(SettingsPath))
            {
                using var settings = JsonDocument.Parse(File.ReadAllText(SettingsPath));
                if (settings.RootElement.TryGetProperty("apiUrl", out var url))
                    ApiUrlBox.Text = url.GetString() ?? ApiUrlBox.Text;
            }
        }
        catch { ConnectionStatus.Text = "Saved settings could not be read; using the default endpoint."; }
    }

    private async void Connect_Click(object sender, RoutedEventArgs e)
    {
        SetBusy(true);
        try
        {
            using var api = new ApiClient(ApiUrlBox.Text.Trim());
            if (!await api.HealthAsync()) throw new InvalidOperationException("API health check did not return OK.");
            var rows = await api.GetDomainsAsync();
            _domains.Clear();
            foreach (var row in rows) _domains.Add(row);
            DomainCount.Text = _domains.Count.ToString();
            ConnectionStatus.Text = "Connected · PAPER MODE";
            Directory.CreateDirectory(Path.GetDirectoryName(SettingsPath)!);
            File.WriteAllText(SettingsPath, JsonSerializer.Serialize(new { apiUrl = ApiUrlBox.Text.Trim() }));
        }
        catch (Exception ex) { ConnectionStatus.Text = "Connection failed"; MessageBox.Show(ex.Message, "DOMAIN SENTINEL", MessageBoxButton.OK, MessageBoxImage.Warning); }
        finally { SetBusy(false); }
    }

    private async void AddDomain_Click(object sender, RoutedEventArgs e)
    {
        var panel = new StackPanel { Margin = new Thickness(4) };
        var domain = new TextBox { MinWidth = 300, Margin = new Thickness(0, 4, 0, 10), ToolTip = "example.com" };
        var price = new TextBox { Margin = new Thickness(0, 4, 0, 0), ToolTip = "Optional asking price in USD" };
        panel.Children.Add(new TextBlock { Text = "Domain name" });
        panel.Children.Add(domain);
        panel.Children.Add(new TextBlock { Text = "Asking price (USD, optional)" });
        panel.Children.Add(price);
        var dialog = new Window {
            Title = "Add domain", Content = panel, SizeToContent = SizeToContent.WidthAndHeight,
            WindowStartupLocation = WindowStartupLocation.CenterOwner, Owner = this,
            ResizeMode = ResizeMode.NoResize
        };
        var save = new Button { Content = "SAVE DOMAIN", Padding = new Thickness(16, 8, 16, 8), Margin = new Thickness(0, 10, 0, 0), IsDefault = true };
        save.Click += (_, _) => dialog.DialogResult = true;
        panel.Children.Add(save);
        if (dialog.ShowDialog() != true) return;
        if (string.IsNullOrWhiteSpace(domain.Text)) { MessageBox.Show("Enter a domain name."); return; }
        if (!string.IsNullOrWhiteSpace(price.Text) &&
            (!double.TryParse(price.Text, System.Globalization.NumberStyles.Number, System.Globalization.CultureInfo.InvariantCulture, out var parsed) || parsed < 0))
        { MessageBox.Show("Enter a valid non-negative USD price, or leave it blank."); return; }
        double? asking = string.IsNullOrWhiteSpace(price.Text) ? null :
            double.Parse(price.Text, System.Globalization.CultureInfo.InvariantCulture);
        SetBusy(true);
        try
        {
            using var api = new ApiClient(ApiUrlBox.Text.Trim());
            await api.AddDomainAsync(domain.Text.Trim(), asking);
            Connect_Click(sender, e);
        }
        catch (Exception ex) { MessageBox.Show(ex.Message, "Could not add domain", MessageBoxButton.OK, MessageBoxImage.Warning); }
        finally { SetBusy(false); }
    }

    private void SetBusy(bool busy)
    {
        IsEnabled = !busy;
        Cursor = busy ? System.Windows.Input.Cursors.Wait : System.Windows.Input.Cursors.Arrow;
    }
}
