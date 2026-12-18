using System.IO;
using System.Threading;
using System.Windows;
using System.Windows.Threading;

namespace Nimbify.Desktop;

public partial class App : Application
{
    private static readonly string LogPath = Path.Combine(Path.GetTempPath(), "nimbify_desktop.log");

    // Один экземпляр: второй запуск не должен делить settings.json и перескакивать окном.
    private const string InstanceMutexName = @"Local\NimbifyDesktopSingleInstance";
    private Mutex? _instanceMutex;

    public App()
    {
        DispatcherUnhandledException += (_, e) => { Log("UI: " + e.Exception); e.Handled = false; };
        AppDomain.CurrentDomain.UnhandledException += (_, e) => Log("DOMAIN: " + e.ExceptionObject);
        TaskScheduler.UnobservedTaskException += (_, e) => Log("TASK: " + e.Exception);
    }

    protected override void OnStartup(StartupEventArgs e)
    {
        _instanceMutex = new Mutex(initiallyOwned: true, InstanceMutexName, out var isFirstInstance);
        if (!isFirstInstance)
        {
            Log("second instance - exit");
            Shutdown();
            return;
        }

        Log("startup");
        try
        {
            base.OnStartup(e);
            var w = new MainWindow();
            MainWindow = w;
            w.Show();
            Log("shown");
        }
        catch (Exception ex)
        {
            Log("BOOT: " + ex);
            throw;
        }
    }

    protected override void OnExit(ExitEventArgs e)
    {
        if (_instanceMutex is not null)
        {
            try { _instanceMutex.ReleaseMutex(); } catch { }
            _instanceMutex.Dispose();
            _instanceMutex = null;
        }
        base.OnExit(e);
    }

    public static void Log(string message)
    {
        try { File.AppendAllText(LogPath, DateTime.Now.ToString("HH:mm:ss.fff") + " " + message + Environment.NewLine); } catch { }
    }
}