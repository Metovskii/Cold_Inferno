// Installer and uninstaller of the demo, one source for both. Compiled by Tools/ci_package_demo.ps1 with the C# compiler
// that is part of Windows (C# 5, .NET Framework 4, present on every Windows 10 and 11).
//   With the embedded payload.zip it is ColdInferno_Demo_Setup.exe; without it, Uninstall.exe.
// Installs for the current user only, so Windows never asks for an administrator.
//   Setup:      [/S] [/D=<folder>] [/NOSHORTCUTS]     /S: no window; exit code 0 = done
//   Uninstall:  [/S]
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Cold Inferno Demo")]
[assembly: AssemblyProduct("Cold Inferno Demo")]
[assembly: AssemblyCompany("Eye Bridge Studios")]
[assembly: AssemblyCopyright("(c) 2026 Eye Bridge Studios")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

static class T
{
    static readonly int Lang = Array.IndexOf(new[] { "tr", "en", "es", "de" }, CultureInfo.CurrentUICulture.TwoLetterISOLanguageName);
    static string Pick(params string[] s) { return s[Lang < 0 ? 1 : Lang]; }
    public static readonly string
        Install = Pick("KUR", "INSTALL", "INSTALAR", "INSTALLIEREN"),
        Play = Pick("OYNA", "PLAY", "JUGAR", "SPIELEN"),
        Close = Pick("Kapat", "Close", "Cerrar", "Schließen"),
        Cancel = Pick("Vazgeç", "Cancel", "Cancelar", "Abbrechen"),
        Change = Pick("Değiştir", "Change", "Cambiar", "Ändern"),
        Folder = Pick("Kurulacak klasör", "Install folder", "Carpeta de instalación", "Zielordner"),
        Desktop = Pick("Masaüstüne kısayol koy", "Add a desktop shortcut", "Crear acceso directo en el escritorio", "Desktop-Verknüpfung anlegen"),
        Working = Pick("Kuruluyor", "Installing", "Instalando", "Wird installiert"),
        Done = Pick("Hazır. İyi avlar.", "Ready. Good hunting.", "Listo. Buena caza.", "Fertig. Gute Jagd."),
        Damaged = Pick("Kurulum dosyası bozuk inmiş. Siteden yeniden indir.", "The setup file is damaged. Please download it again.", "El archivo de instalación está dañado. Descárgalo de nuevo.", "Die Setup-Datei ist beschädigt. Bitte erneut herunterladen."),
        NoSpace = Pick("Bu diskte yeterli yer yok. Gereken: {0} MB.", "Not enough space on this disk. Needed: {0} MB.", "No hay espacio suficiente en el disco. Se necesitan {0} MB.", "Nicht genug Speicherplatz. Benötigt: {0} MB."),
        NoWrite = Pick("Bu klasöre yazılamıyor. Başka bir klasör seç.", "This folder cannot be written to. Choose another one.", "No se puede escribir en esta carpeta. Elige otra.", "In diesen Ordner kann nicht geschrieben werden. Wähle einen anderen."),
        Running = Pick("Oyun açık. Önce oyunu kapat.", "The game is running. Close it first.", "El juego está abierto. Ciérralo primero.", "Das Spiel läuft noch. Bitte zuerst schließen."),
        Ask = Pick("Cold Inferno Demo bilgisayarından kaldırılsın mı?", "Remove Cold Inferno Demo from this computer?", "¿Quitar Cold Inferno Demo de este equipo?", "Cold Inferno Demo von diesem Computer entfernen?"),
        Removed = Pick("Cold Inferno Demo kaldırıldı.", "Cold Inferno Demo was removed.", "Cold Inferno Demo se ha eliminado.", "Cold Inferno Demo wurde entfernt.");
}

class SetupException : Exception { public SetupException(string text) : base(text) { } }

static class Product
{
    public const string Name = "Cold Inferno Demo";
    public const string Exe = @"Doomlike\Binaries\Win64\Cold Inferno Demo.exe";
    public const string List = "install.lst";   // every file the setup wrote: the uninstaller deletes these and nothing else
    const string Key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\ColdInfernoDemo";
    static readonly string StartLink = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), Name + ".lnk");
    static readonly string DesktopLink = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), Name + ".lnk");

    public static Stream Resource(string name) { return Assembly.GetExecutingAssembly().GetManifestResourceStream(name); }

    public static string DefaultFolder()
    {
        using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Key))
        {
            string old = k == null ? null : k.GetValue("InstallLocation") as string;
            if (!string.IsNullOrEmpty(old)) return old;
        }
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", Name);
    }

    static void CheckNotRunning(string dir)
    {
        string exe = Path.Combine(dir, Exe);
        if (!File.Exists(exe)) return;
        try { using (File.Open(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { } }
        catch (IOException) { throw new SetupException(T.Running); }
    }

    public static void Install(string dir, bool links, bool desktop, Action<double> progress, Func<bool> cancelled)
    {
        dir = Path.GetFullPath(dir);
        CheckNotRunning(dir);
        // a half finished download must not become a half working game
        using (Stream zip = Resource("payload.zip"))
        using (SHA256 sha = SHA256.Create())
        using (StreamReader want = new StreamReader(Resource("payload.sha256")))
            if (!BitConverter.ToString(sha.ComputeHash(zip)).Replace("-", "").Equals(want.ReadToEnd().Trim(), StringComparison.OrdinalIgnoreCase))
                throw new SetupException(T.Damaged);

        List<string> written = new List<string>();
        bool complete = false;
        try
        {
            using (ZipArchive zip = new ZipArchive(Resource("payload.zip"), ZipArchiveMode.Read))
            {
                long total = 0, done = 0;
                foreach (ZipArchiveEntry e in zip.Entries) total += e.Length;
                try
                {
                    Directory.CreateDirectory(dir);
                    string probe = Path.Combine(dir, "setup.tmp");
                    File.WriteAllText(probe, "");
                    File.Delete(probe);
                }
                catch (UnauthorizedAccessException) { throw new SetupException(T.NoWrite); }
                catch (IOException) { throw new SetupException(T.NoWrite); }
                string root = Path.GetPathRoot(dir);
                if (!root.StartsWith(@"\\") && new DriveInfo(root).AvailableFreeSpace < total + (50L << 20))
                    throw new SetupException(string.Format(T.NoSpace, (total >> 20) + 50));

                byte[] buffer = new byte[1 << 20];
                foreach (ZipArchiveEntry e in zip.Entries)
                {
                    string rel = e.FullName.Replace('/', '\\');
                    string path = Path.Combine(dir, rel);
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    written.Add(rel);
                    using (Stream from = e.Open())
                    using (FileStream to = File.Create(path))
                    {
                        int n;
                        while ((n = from.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            if (cancelled()) throw new OperationCanceledException();
                            to.Write(buffer, 0, n);
                            done += n;
                            progress((double)done / total);
                        }
                    }
                }
                File.WriteAllLines(Path.Combine(dir, List), written.ToArray(), Encoding.UTF8);
                string exe = Path.Combine(dir, Exe), remove = Path.Combine(dir, "Uninstall.exe");
                using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Key))
                {
                    k.SetValue("DisplayName", Name);
                    k.SetValue("DisplayVersion", "1.0.0");
                    k.SetValue("Publisher", "Eye Bridge Studios");
                    k.SetValue("DisplayIcon", exe);
                    k.SetValue("InstallLocation", dir);
                    k.SetValue("UninstallString", "\"" + remove + "\"");
                    k.SetValue("QuietUninstallString", "\"" + remove + "\" /S");
                    k.SetValue("EstimatedSize", (int)(total >> 10), RegistryValueKind.DWord);
                    k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                    k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                }
                if (links) Link(StartLink, exe);
                if (links && desktop) Link(DesktopLink, exe);
                complete = true;
            }
        }
        finally
        {
            if (!complete) Clean(dir, written);
        }
    }

    static void Link(string file, string exe)
    {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link = shell.CreateShortcut(file);
        link.TargetPath = exe;
        link.WorkingDirectory = Path.GetDirectoryName(exe);
        link.IconLocation = exe + ",0";
        link.Description = Name;
        link.Save();
    }

    /** Deletes the listed files, then the folders that are empty after that. Anything else in the folder stays. */
    static void Clean(string dir, IEnumerable<string> files)
    {
        string root = Path.GetFullPath(dir).TrimEnd('\\') + "\\";
        HashSet<string> folders = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        List<string> all = new List<string>(files);
        all.Add(List);
        foreach (string rel in all)
        {
            if (rel.Trim().Length == 0) continue;
            string path = Path.GetFullPath(Path.Combine(root, rel));
            if (!path.StartsWith(root, StringComparison.OrdinalIgnoreCase)) continue;
            for (int attempt = 0; attempt < 20 && File.Exists(path); ++attempt)   // the first Uninstall.exe may still be closing
            {
                try { File.Delete(path); }
                catch (IOException) { Thread.Sleep(100); }
                catch (UnauthorizedAccessException) { Thread.Sleep(100); }
            }
            for (string d = Path.GetDirectoryName(path); d.Length >= root.Length - 1; d = Path.GetDirectoryName(d)) folders.Add(d);
        }
        List<string> deepest = new List<string>(folders);
        deepest.Sort((a, b) => b.Length.CompareTo(a.Length));
        foreach (string d in deepest)
            try { if (Directory.Exists(d) && Directory.GetFileSystemEntries(d).Length == 0) Directory.Delete(d); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
    }

    public static void Uninstall(string dir)
    {
        string list = Path.Combine(dir, List);
        if (!File.Exists(list)) throw new SetupException(list + "?");
        CheckNotRunning(dir);
        Clean(dir, File.ReadAllLines(list, Encoding.UTF8));
        foreach (string link in new[] { StartLink, DesktopLink })
        {
            if (!File.Exists(link)) continue;
            dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            string target = shell.CreateShortcut(link).TargetPath;
            if (target.StartsWith(dir, StringComparison.OrdinalIgnoreCase)) File.Delete(link);
        }
        Registry.CurrentUser.DeleteSubKeyTree(Key, false);
    }
}

class Window : Form
{
    static readonly Color Night = Color.FromArgb(11, 18, 38), Gold = Color.FromArgb(255, 200, 87), Ice = Color.FromArgb(220, 235, 255), Slab = Color.FromArgb(34, 46, 84);
    readonly float k;
    readonly Button main = new Button(), change = new Button(), side = new Button();
    readonly CheckBox desktop = new CheckBox();
    readonly Label title = new Label(), path = new Label(), status = new Label();
    readonly Panel track = new Panel(), bar = new Panel();
    string dir = Product.DefaultFolder();
    volatile bool cancel;
    bool busy, done;

    int S(int n) { return (int)Math.Round(n * k); }

    void Put(Control c, int x, int y, int w, int h, float size, Color ink)
    {
        c.SetBounds(S(x), S(y), S(w), S(h));
        c.Font = new Font("Segoe UI", size);
        c.ForeColor = ink;
        Controls.Add(c);
    }

    static void Flat(Button b, Color fill)
    {
        b.FlatStyle = FlatStyle.Flat;
        b.FlatAppearance.BorderSize = 0;
        b.BackColor = fill;
        b.Cursor = Cursors.Hand;
    }

    public Window()
    {
        using (Graphics g = Graphics.FromHwnd(IntPtr.Zero)) k = g.DpiX / 96f;
        AutoScaleMode = AutoScaleMode.None;
        Text = Product.Name;
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor = Night;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(S(720), S(536));
        PictureBox art = new PictureBox { Image = Image.FromStream(Product.Resource("banner.png")), SizeMode = PictureBoxSizeMode.StretchImage };
        Put(art, 0, 0, 720, 336, 9, Ice);

        title.Text = T.Folder;
        Put(title, 32, 358, 480, 22, 9.5f, Color.FromArgb(150, 172, 214));
        path.Text = dir;
        path.AutoEllipsis = true;
        Put(path, 32, 380, 540, 26, 11, Color.White);
        change.Text = T.Change;
        Flat(change, Slab);
        Put(change, 588, 374, 100, 34, 9.5f, Color.White);
        desktop.Text = T.Desktop;
        desktop.Checked = true;
        Put(desktop, 34, 420, 480, 28, 10, Ice);
        track.BackColor = Slab;
        Put(track, 32, 408, 656, 14, 9, Ice);
        bar.BackColor = Color.FromArgb(143, 230, 255);
        track.Controls.Add(bar);
        bar.SetBounds(0, 0, 0, S(14));
        track.Visible = false;
        status.AutoEllipsis = true;
        Put(status, 32, 476, 400, 40, 10, Ice);
        status.TextAlign = ContentAlignment.MiddleLeft;
        side.Text = T.Cancel;
        Flat(side, Slab);
        Put(side, 444, 468, 100, 48, 10.5f, Color.White);
        main.Text = T.Install;
        Flat(main, Gold);
        Put(main, 556, 468, 132, 48, 12, Night);
        main.Font = new Font("Segoe UI Semibold", 12);
        AcceptButton = main;

        change.Click += delegate
        {
            using (FolderBrowserDialog f = new FolderBrowserDialog { Description = T.Folder, SelectedPath = Path.GetDirectoryName(dir) })
                if (f.ShowDialog(this) == DialogResult.OK)
                {
                    // always a folder of its own, never loose files in Documents or on the desktop
                    dir = Path.GetFileName(f.SelectedPath) == Product.Name ? f.SelectedPath : Path.Combine(f.SelectedPath, Product.Name);
                    path.Text = dir;
                    status.Text = "";
                }
        };
        side.Click += delegate { if (busy) cancel = true; else Close(); };
        main.Click += delegate { if (done) Launch(); else Begin(); };
        FormClosing += delegate(object s, FormClosingEventArgs e) { if (busy) { cancel = true; e.Cancel = true; } };
    }

    void Launch()
    {
        string exe = Path.Combine(dir, Product.Exe);
        Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = Path.GetDirectoryName(exe) });
        Close();
    }

    void Begin()
    {
        busy = true;
        cancel = false;
        main.Enabled = change.Visible = desktop.Visible = false;
        track.Visible = true;
        status.ForeColor = Ice;
        status.Text = T.Working;
        bool link = desktop.Checked;
        int shown = -1;
        new Thread(() =>
        {
            string error = null;
            bool stopped = false;
            try
            {
                Product.Install(dir, true, link, p =>
                {
                    int now = (int)(p * 1000);
                    if (now == shown) return;
                    shown = now;
                    BeginInvoke((Action)(() => { bar.Width = (int)(track.Width * p); status.Text = T.Working + "  %" + (int)(p * 100); }));
                }, () => cancel);
            }
            catch (OperationCanceledException) { stopped = true; }
            catch (Exception e) { error = e.Message; }
            BeginInvoke((Action)(() => Finish(error, stopped)));
        }) { IsBackground = false }.Start();
    }

    void Finish(string error, bool stopped)
    {
        busy = false;
        main.Enabled = true;
        if (error == null && !stopped)
        {
            done = true;
            main.Text = T.Play;
            side.Text = T.Close;
            status.Text = T.Done;
            main.Focus();
            return;
        }
        track.Visible = false;
        bar.Width = 0;
        change.Visible = desktop.Visible = true;
        status.ForeColor = Gold;
        status.Text = error ?? "";
    }
}

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        bool silent = Array.IndexOf(args, "/S") >= 0;
        try
        {
            if (Product.Resource("payload.zip") == null) return Remove(args, silent);
            bool first;
            using (Mutex one = new Mutex(true, "ColdInfernoDemoSetup", out first))
            {
                if (!first) return 1;
                if (!silent) { Application.Run(new Window()); return 0; }
                string dir = Product.DefaultFolder();
                foreach (string a in args) if (a.StartsWith("/D=")) dir = a.Substring(3);
                Product.Install(dir, Array.IndexOf(args, "/NOSHORTCUTS") < 0, true, p => { }, () => false);
                return 0;
            }
        }
        catch (Exception e)
        {
            if (silent) Console.Error.WriteLine(e);
            else MessageBox.Show(e.Message, Product.Name, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
    }

    /** A running program cannot delete itself: a copy in the temporary folder does the work. */
    static int Remove(string[] args, bool silent)
    {
        string dir = null;
        foreach (string a in args) if (a.StartsWith("/FROM=")) dir = a.Substring(6);
        if (dir == null)
        {
            if (!silent && MessageBox.Show(T.Ask, Product.Name, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return 1;
            string here = Application.ExecutablePath;
            string copy = Path.Combine(Path.GetTempPath(), "ColdInfernoDemo_Uninstall.exe");
            File.Copy(here, copy, true);
            Process.Start(new ProcessStartInfo(copy, "\"/FROM=" + Path.GetDirectoryName(here) + "\"" + (silent ? " /S" : "")) { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
            return 0;
        }
        Product.Uninstall(dir);
        if (!silent) MessageBox.Show(T.Removed, Product.Name, MessageBoxButtons.OK, MessageBoxIcon.Information);
        return 0;
    }
}
