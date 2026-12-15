using System;
using Microsoft.Windows.Widgets.Providers;

namespace StundenplanWidget
{
    /// Was das Board dem Anbieter meldet. Jeder Aufruf kommt auf einem eigenen Thread; die Werte werden hier kopiert und der Rest läuft auf dem
    /// Thread der App (WidgetApp.Post) – dort liegen auch die Daten. Hier steht nichts, was ein Nutzer sieht, und nichts mit Daten (SI-7).
    internal sealed class WidgetProvider : IWidgetProvider, IWidgetProvider2
    {
        readonly WidgetApp app;
        readonly KartenDienst dienst;

        public WidgetProvider(WidgetApp app, KartenDienst dienst)
        {
            this.app = app; this.dienst = dienst;
            Wiederherstellen();
        }

        /// Das Board hat Widgets angeheftet, die schon da waren, als das Programm (neu) startete: ihr Zustand steht bei ihm (CustomState).
        void Wiederherstellen()
        {
            try
            {
                foreach (var info in WidgetManager.GetDefault().GetWidgetInfos())
                    Anlegen(info.WidgetContext, info.CustomState);
            }
            catch (Exception ex) { Program.Log(ex); }
        }

        void Anlegen(WidgetContext c, string aufbewahrt)
        {
            string id = c.Id, art = c.DefinitionId, groesse = c.Size.ToString();
            app.Post(delegate { dienst.Anlegen(id, art, groesse, aufbewahrt); app.ArmChangeTimer(); });
        }

        public void CreateWidget(WidgetContext widgetContext) { Anlegen(widgetContext, null); }

        public void DeleteWidget(string widgetId, string customState)
        {
            app.Post(delegate { dienst.Entfernen(widgetId); });
        }

        public void OnActionInvoked(WidgetActionInvokedArgs args)
        {
            string id = args.WidgetContext.Id, verb = args.Verb, daten = args.Data;
            app.Post(delegate { dienst.Aktion(id, verb, daten); });
        }

        public void OnWidgetContextChanged(WidgetContextChangedArgs args) { Anlegen(args.WidgetContext, null); }

        public void Activate(WidgetContext widgetContext) { Anlegen(widgetContext, null); }

        public void Deactivate(string widgetId) { }

        public void OnCustomizationRequested(WidgetCustomizationRequestedArgs args)
        {
            string id = args.WidgetContext.Id;
            app.Post(delegate { dienst.Anpassen(id); });
        }
    }
}
