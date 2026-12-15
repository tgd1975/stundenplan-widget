using System;
using System.Runtime.InteropServices;
using Microsoft.Windows.Widgets.Providers;
using WinRT;

namespace StundenplanWidget
{
    // Klassenfabrik für den COM-Server, wie in Microsofts Anleitung
    // (https://learn.microsoft.com/windows/apps/develop/widgets/implement-widget-provider-cs).

    [ComImport, ComVisible(false), InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("00000001-0000-0000-C000-000000000046")]
    internal interface IClassFactory
    {
        [PreserveSig]
        int CreateInstance(IntPtr pUnkOuter, ref Guid riid, out IntPtr ppvObject);

        [PreserveSig]
        int LockServer(bool fLock);
    }

    [ComVisible(true)]
    internal sealed class WidgetProviderFactory : IClassFactory
    {
        const int CLASS_E_NOAGGREGATION = -2147221232;
        readonly WidgetApp app;
        readonly KartenDienst dienst;

        public WidgetProviderFactory(WidgetApp app, KartenDienst dienst) { this.app = app; this.dienst = dienst; }

        public int CreateInstance(IntPtr pUnkOuter, ref Guid riid, out IntPtr ppvObject)
        {
            ppvObject = IntPtr.Zero;
            if (pUnkOuter != IntPtr.Zero) return CLASS_E_NOAGGREGATION;

            var provider = IntPtr.Zero;
            try
            {
                provider = MarshalInspectable<IWidgetProvider>.FromManaged(new WidgetProvider(app, dienst));
                return Marshal.QueryInterface(provider, in riid, out ppvObject);
            }
            catch (Exception e)
            {
                Program.Log(e);
                return Marshal.GetHRForException(e);
            }
            finally
            {
                if (provider != IntPtr.Zero) Marshal.Release(provider);
            }
        }

        int IClassFactory.LockServer(bool fLock) { return 0; }
    }
}
