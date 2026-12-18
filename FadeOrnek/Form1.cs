using System.Diagnostics;

namespace FadeOrnek;

public partial class Form1 : Form
{
    private readonly System.Windows.Forms.Timer fadeTimer = new();
    private readonly Stopwatch kronometre = new();

    private const int SureMs = 800;        // Toplam animasyon süresi
    private const int KareAraligiMs = 15;  // ~60 FPS
    private const double BaslangicOpacity = 0.01; // 0 yerine 0.01: görev çubuğunda görünür kalsın

    public Form1()
    {
        InitializeComponent();

        Opacity = BaslangicOpacity;

        fadeTimer.Interval = KareAraligiMs;
        fadeTimer.Tick += FadeTimer_Tick;
    }

    protected override void OnShown(EventArgs e)
    {
        base.OnShown(e);

        // Form tamamen görünür olduktan sonra animasyonu başlat
        Opacity = BaslangicOpacity;
        kronometre.Restart();
        fadeTimer.Start();
    }

    private void FadeTimer_Tick(object? sender, EventArgs e)
    {
        double oran = Math.Min(kronometre.ElapsedMilliseconds / (double)SureMs, 1.0);

        // Ease-out: başta hızlı, sona doğru yavaşlayan geçiş
        double yumusak = 1.0 - Math.Pow(1.0 - oran, 3);

        Opacity = BaslangicOpacity + (1.0 - BaslangicOpacity) * yumusak;

        if (oran >= 1.0)
        {
            Opacity = 1.0;
            fadeTimer.Stop();
        }
    }

    private void BtnKapat_Click(object? sender, EventArgs e)
    {
        fadeTimer.Stop();
        Close();
    }

    protected override void OnFormClosed(FormClosedEventArgs e)
    {
        fadeTimer.Stop();
        fadeTimer.Dispose();
        base.OnFormClosed(e);
    }
}
