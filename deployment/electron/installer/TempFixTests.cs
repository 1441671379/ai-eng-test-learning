using System;
using System.Diagnostics;
using System.IO;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Text;

internal static class TempFixTests
{
    private static void Check(bool condition, string message)
    {
        if (!condition) throw new Exception(message);
    }

    private static void Exercise(string root, string probe)
    {
        Directory.CreateDirectory(root);
        string denied = Path.Combine(root, "denied-temp");
        Directory.CreateDirectory(denied);
        DirectorySecurity original = Directory.GetAccessControl(denied);
        try
        {
            DirectorySecurity restricted = Directory.GetAccessControl(denied);
            restricted.AddAccessRule(new FileSystemAccessRule(WindowsIdentity.GetCurrent().User,
                FileSystemRights.CreateFiles | FileSystemRights.CreateDirectories, AccessControlType.Deny));
            Directory.SetAccessControl(denied, restricted);
            Environment.SetEnvironmentVariable("TEMP", denied);
            Environment.SetEnvironmentVariable("TMP", denied);
            bool refused = false;
            try { Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "is-original.tmp")); }
            catch (UnauthorizedAccessException) { refused = true; }
            Check(refused, "The old temporary directory must actually deny directory creation");

            string selected = SetupBootstrap.PrepareInstallerTemp(Path.Combine(root, "user-local-data"));
            string report = Path.Combine(root, "probe-result.txt");
            ProcessStartInfo info = SetupBootstrap.InstallerStartInfo(probe,
                new[] { "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/PROBEREPORT=" + report }, selected);
            Check(!info.UseShellExecute, "Use explicit child process environment");
            Check(info.EnvironmentVariables["TEMP"] == selected && info.EnvironmentVariables["TMP"] == selected,
                "Both child temp variables must select the checked directory");
            Check(Environment.GetEnvironmentVariable("TEMP") == denied, "No persistent/parent environment change");
            int exitCode;
            using (Process child = Process.Start(info))
            {
                if (!child.WaitForExit(15000)) { child.Kill(); throw new Exception("Inno temp probe timed out"); }
                exitCode = child.ExitCode;
            }
            Check(File.Exists(report), "The actual Inno engine must initialize with denied inherited TEMP; exit=" + exitCode +
                "; temp path length=" + selected.Length + "; log=" +
                (File.Exists(Path.Combine(selected, "setup.log")) ? File.ReadAllText(Path.Combine(selected, "setup.log")) : "missing"));
            string[] paths = File.ReadAllLines(report, Encoding.UTF8);
            Check(paths.Length == 2, "GetTempDir and {tmp} must both be reported");
            foreach (string item in paths)
                Check(Path.GetFullPath(item).StartsWith(Path.GetFullPath(selected) + Path.DirectorySeparatorChar,
                    StringComparison.OrdinalIgnoreCase), "Native Inno selected the wrong temp directory: " + item);
            Check(File.Exists(Path.Combine(selected, "setup.log")), "An installation log must be retained");
            ProcessStartInfo custom = SetupBootstrap.InstallerStartInfo(probe, new[] { "/LOG=custom.log" }, selected);
            Check(!custom.Arguments.Contains("setup.log"), "Preserve an explicitly supplied log argument");
            Console.WriteLine("PASS: denied TEMP reproduced; actual Inno engine initialized using isolated temp");
        }
        finally { Directory.SetAccessControl(denied, original); }
    }

    private static int Main(string[] args)
    {
        try
        {
            Exercise(Path.Combine(args[0], "regular"), args[1]);
            Exercise(Path.Combine(args[0], "spaces & \u5b66\u4e60 !"), args[1]);
            string blocked = Path.Combine(args[0], "not-a-directory");
            File.WriteAllText(blocked, "keep this file");
            bool rejected = false;
            try { SetupBootstrap.PrepareInstallerTemp(blocked); }
            catch (IOException) { rejected = true; }
            Check(rejected && File.ReadAllText(blocked) == "keep this file", "A blocked fallback path must fail without modifying it");
            Console.WriteLine("PASS: blocked fallback reports failure without modifying existing files");
            return 0;
        }
        catch (Exception error) { Console.Error.WriteLine(error); return 1; }
    }
}
