using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace SMST
{
    /// <summary>
    /// Read-only graph for the thermodynamic store: current output power and
    /// machine temperature over a rolling 10-day window (one sample per 1000
    /// game ticks).  Both curves use the same normalized Y scale: the top of
    /// the graph is 1 MW / 600 °C.
    /// </summary>
    public class Window_SMSTThermalGraph : Window
    {
        private readonly CompPowerPlantSolarTower comp;
        private static readonly Color PowerColor = new Color(0.40f, 0.82f, 0.98f, 1f);
        private static readonly Color TemperatureColor = new Color(1f, 0.59f, 0.25f, 1f);

        public Window_SMSTThermalGraph(CompPowerPlantSolarTower comp)
        {
            this.comp = comp;
            optionalTitle = "SMST_ThermalGraphTitle".Translate();
            doCloseX = true;
            draggable = true;
            resizeable = false;
            preventCameraMotion = true;
        }

        public override Vector2 InitialSize
        {
            get { return new Vector2(820f, 560f); }
        }

        public override void DoWindowContents(Rect inRect)
        {
            float y = 0f;
            Text.Font = GameFont.Small;
            if (comp == null)
            {
                Widgets.Label(new Rect(0f, y, inRect.width, 24f), "SMST_ThermalGraphNoData".Translate());
                return;
            }

            string current = "SMST_ThermalGraphCurrent".Translate(
                comp.CurrentPowerKilowatts.ToString("F1"),
                comp.TemperatureKelvin.ToString("F0"),
                CompPowerPlantSolarTower.WorkingTemperatureKelvin.ToString("F0"));
            Widgets.Label(new Rect(0f, y, inRect.width, 24f), current);
            y += 30f;

            // Legend
            Widgets.DrawBoxSolid(new Rect(0f, y + 6f, 14f, 14f), PowerColor);
            Widgets.Label(new Rect(20f, y, 170f, 24f), "SMST_ThermalGraphLegendPower".Translate());
            Widgets.DrawBoxSolid(new Rect(200f, y + 6f, 14f, 14f), TemperatureColor);
            Widgets.Label(new Rect(220f, y, 180f, 24f), "SMST_ThermalGraphLegendTemperature".Translate());
            y += 30f;

            const float leftMargin = 132f;
            const float bottomMargin = 28f;
            Rect graph = new Rect(leftMargin, y + 4f, inRect.width - leftMargin - 8f, Mathf.Max(100f, inRect.height - y - bottomMargin));
            Widgets.DrawBoxSolid(graph, new Color(0.07f, 0.10f, 0.13f, 0.95f));

            Color gridColor = new Color(1f, 1f, 1f, 0.12f);
            Text.Font = GameFont.Tiny;
            for (int i = 0; i <= 4; i++)
            {
                float frac = i / 4f;
                float lineY = graph.yMax - frac * graph.height;
                Widgets.DrawLineHorizontal(graph.x, lineY, graph.width, gridColor);
                float lineX = graph.x + frac * graph.width;
                Widgets.DrawLine(new Vector2(lineX, graph.y), new Vector2(lineX, graph.yMax), gridColor, 1f);
                float tempLabel = frac * CompPowerPlantSolarTower.WorkingTemperatureKelvin;
                string yLabel = (frac * 1000f).ToString("F0") + " kW / " + tempLabel.ToString("F0") + " K";
                Widgets.Label(new Rect(0f, lineY - 9f, leftMargin - 6f, 18f), yLabel);
                string xLabel = i == 0
                    ? "SMST_ThermalGraphTenDays".Translate()
                    : (i == 4 ? "SMST_ThermalGraphNow".Translate() : "-" + (10f - i * 2.5f).ToString("F1") + "d");
                Widgets.Label(new Rect(graph.x + frac * graph.width - 30f, graph.yMax + 3f, 70f, 20f), xLabel);
            }
            Text.Font = GameFont.Small;

            List<ThermalSample> history = comp.ThermalHistory;
            int now = Find.TickManager.TicksGame;
            int windowTicks = CompPowerPlantSolarTower.HistoryWindowDays * 60000;
            int startTick = now - windowTicks;
            bool havePrev = false;
            Vector2 prevPower = Vector2.zero;
            Vector2 prevTemp = Vector2.zero;
            for (int i = 0; i < history.Count; i++)
            {
                ThermalSample s = history[i];
                if (s == null || s.tick < startTick) continue;
                float x = graph.x + Mathf.Clamp01((s.tick - startTick) / (float)windowTicks) * graph.width;
                float powerY = graph.yMax - Mathf.Clamp01(s.powerWatts / 1000000f) * graph.height;
                float tempY = graph.yMax - Mathf.Clamp01(s.temperatureKelvin / CompPowerPlantSolarTower.WorkingTemperatureKelvin) * graph.height;
                Vector2 powerPoint = new Vector2(x, powerY);
                Vector2 tempPoint = new Vector2(x, tempY);
                if (havePrev)
                {
                    Widgets.DrawLine(prevPower, powerPoint, PowerColor, 2f);
                    Widgets.DrawLine(prevTemp, tempPoint, TemperatureColor, 2f);
                }
                prevPower = powerPoint;
                prevTemp = tempPoint;
                havePrev = true;
            }
            if (!havePrev)
            {
                Widgets.Label(new Rect(graph.x + 10f, graph.y + 10f, graph.width - 20f, 22f), "SMST_ThermalGraphNoData".Translate());
            }
        }
    }
}
