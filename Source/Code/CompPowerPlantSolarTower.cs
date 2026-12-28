using System.Collections.Generic;
using System.Text;
using RimWorld;
using UnityEngine;
using Verse;

namespace SMST
{
    public class ThermalSample : IExposable
    {
        public int tick;
        public float powerWatts;
        public float temperatureKelvin;

        public void ExposeData()
        {
            Scribe_Values.Look(ref tick, "tick", 0);
            Scribe_Values.Look(ref powerWatts, "powerWatts", 0f);
            Scribe_Values.Look(ref temperatureKelvin, "temperatureKelvin", 0f);
        }
    }

    /// <summary>
    /// Replaces grid electricity storage with a thermodynamic heat store.
    /// Thermal efficiency is the fraction 0..1 of usable stored heat.
    /// Temperature is a 0..1000 K temperature difference (0 K = cold/empty,
    /// ignoring ambient temperature).  Output uses the generated 0..1000 K
    /// lookup table: 0 W at and below 100 K, then linearly rising (ReLU) to
    /// 163,000 W at 1000 K.  Temperature evolves through the exact analytic
    /// solution of dT/dt = 3.0 S (1200 - T) - 0.5 T (days), updated once per
    /// 100 ticks with the current precomputed-trig solar/weather efficiency.
    /// The piecewise-constant-S exact step is:
    ///   A = k_h S + k_c; T_eq = k_h S T_res / A;
    ///   T(t+dt) = T_eq + (T(t)-T_eq) exp(-A dt), dt = 100/60000 days.
    /// A temperature curve
    /// (one sample per 1,000 game ticks, rolling 10-day window) is exposed in
    /// the inspection panel's thermal graph window.
    /// </summary>
    // Deliberately derives from the generic CompPowerPlant, not the vanilla
    // CompPowerPlantSolar: this building must not rely on or alter vanilla
    // solar-panel behavior.  Its power output is entirely our thermal lookup.
    public class CompPowerPlantSolarTower : CompPowerPlant
    {
        public const int ThermalStateCount = 64;
        public const float WorkingTemperatureKelvin = 1000f; // max-power molten-salt working temperature
        public const int SampleIntervalTicks = 1000;
        public const int HistoryWindowDays = 10;
        public const int ThermalUpdateIntervalTicks = 100;
        public const float KHeatPerDay = 3.0f;
        public const float KLossPerDay = 0.5f;
        public const float ReservoirTemperatureKelvin = 1200f;
        private const float TicksPerDay = 60000f;

        private const int HistoryWindowTicks = HistoryWindowDays * 60000;

        private float thermalEfficiency;
        private float climateEfficiency;
        private float climateSeasonalEfficiency;
        private float climateWeatherEfficiency;
        private float climateLatitude;
        private List<ThermalSample> thermalHistory = new List<ThermalSample>();

        public float ClimateEfficiency { get { return climateEfficiency; } }
        public float ClimateSeasonalEfficiency { get { return climateSeasonalEfficiency; } }
        public float ClimateWeatherEfficiency { get { return climateWeatherEfficiency; } }
        public float ClimateLatitude { get { return climateLatitude; } }

        /// <summary>Usable stored thermal energy fraction (0..1).</summary>
        public float ThermalEfficiency
        {
            get { return thermalEfficiency; }
        }

        /// <summary>Temperature difference (K): 0 K cold/empty to 1000 K at full power. Ambient temperature is ignored.</summary>
        public float TemperatureKelvin
        {
            get { return thermalEfficiency * WorkingTemperatureKelvin; }
        }

        /// <summary>64-state visual index: 0 = cold/empty, 63 = 1000 K/full output.</summary>
        public int ThermalStateIndex
        {
            get { return Mathf.Clamp(Mathf.RoundToInt(thermalEfficiency * (ThermalStateCount - 1)), 0, ThermalStateCount - 1); }
        }

        public List<ThermalSample> ThermalHistory
        {
            get
            {
                if (thermalHistory == null) thermalHistory = new List<ThermalSample>();
                return thermalHistory;
            }
        }

        public float CurrentPowerKilowatts
        {
            get { return PowerOutput / 1000f; }
        }

        public override void PostSpawnSetup(bool respawnAfterLoad)
        {
            base.PostSpawnSetup(respawnAfterLoad);
            thermalEfficiency = Mathf.Clamp01(thermalEfficiency);
            if (thermalHistory == null) thermalHistory = new List<ThermalSample>();
            UpdateDesiredPowerOutput();
        }

        public override void PostExposeData()
        {
            base.PostExposeData();
            Scribe_Values.Look(ref thermalEfficiency, "smstThermalEfficiency", 0f);
            Scribe_Collections.Look(ref thermalHistory, "smstThermalHistory", LookMode.Deep);
            if (Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                if (thermalHistory == null) thermalHistory = new List<ThermalSample>();
                thermalHistory.RemoveAll(s => s == null);
            }
            thermalEfficiency = Mathf.Clamp01(thermalEfficiency);
        }

        public override void CompTick()
        {
            if (Find.TickManager.TicksGame % ThermalUpdateIntervalTicks == 0)
                UpdateThermalEfficiency();
            base.CompTick();
            RecordSampleIfDue();
        }

        private void UpdateThermalEfficiency()
        {
            if (parent == null || parent.Map == null) return;

            // Efficiency is refreshed only once per 100 ticks.  It uses the
            // precomputed sin/cos table, the active weather and the local day.
            climateEfficiency = SolarClimate.GetEfficiency(parent.Map, out climateSeasonalEfficiency, out climateWeatherEfficiency);
            climateLatitude = Find.WorldGrid.LongLatOf(parent.Map.Tile).y;
            float nextTemperature = AdvanceTemperatureKelvin(TemperatureKelvin, climateEfficiency);
            thermalEfficiency = Mathf.Clamp01(nextTemperature / WorkingTemperatureKelvin);
        }

        /// <summary>Exact analytic solution advanced by dt = 100 ticks with constant S.</summary>
        public static float AdvanceTemperatureKelvin(float currentKelvin, float heatingEfficiency)
        {
            float s = Mathf.Clamp01(heatingEfficiency);
            float a = KHeatPerDay * s + KLossPerDay;
            float equilibrium = KHeatPerDay * s * ReservoirTemperatureKelvin / a;
            float dtDays = ThermalUpdateIntervalTicks / TicksPerDay;
            return Mathf.Clamp(equilibrium + (currentKelvin - equilibrium) * Mathf.Exp(-a * dtDays), 0f, WorkingTemperatureKelvin);
        }

        private void RecordSampleIfDue()
        {
            if (parent == null || parent.Map == null) return;
            int now = Find.TickManager.TicksGame;
            List<ThermalSample> history = ThermalHistory;
            if (history.Count > 0 && now - history[history.Count - 1].tick < SampleIntervalTicks) return;
            history.Add(new ThermalSample
            {
                tick = now,
                powerWatts = PowerOutput,
                temperatureKelvin = TemperatureKelvin
            });
            while (history.Count > 1 && history[0].tick < now - HistoryWindowTicks)
                history.RemoveAt(0);
        }

        protected override float DesiredPowerOutput
        {
            get
            {
                // 0..1000 K -> W lookup generated by Python 3.12 + NumPy.
                // 0 W at/below 250 K; linear above 250 K to 1 MW at 1000 K.
                return ThermalLookup.PowerWattsAt(TemperatureKelvin);
            }
        }

        public override string CompInspectStringExtra()
        {
            StringBuilder sb = new StringBuilder();
            string baseString = base.CompInspectStringExtra();
            if (!string.IsNullOrEmpty(baseString)) sb.AppendLine(baseString);
            sb.Append("SMST_PowerTemperature".Translate(CurrentPowerKilowatts.ToString("F1"), TemperatureKelvin.ToString("F0")));
            sb.AppendLine();
            sb.Append("SMST_EfficiencyBreakdown".Translate(
                climateWeatherEfficiency.ToString("F2"),
                climateSeasonalEfficiency.ToString("F2"),
                (climateEfficiency * 100f).ToString("F0")));
            sb.AppendLine();
            sb.Append("SMST_LatitudeValue".Translate(climateLatitude.ToString("F1")));
            return sb.ToString();
        }

        public override IEnumerable<Gizmo> CompGetGizmosExtra()
        {
            foreach (Gizmo gizmo in base.CompGetGizmosExtra()) yield return gizmo;
            if (parent == null || parent.Faction != Faction.OfPlayer) yield break;
            Command_Action action = new Command_Action();
            action.defaultLabel = "SMST_ThermalGraphButton".Translate();
            action.defaultDesc = "SMST_ThermalGraphButtonDesc".Translate();
            action.icon = ContentFinder<Texture2D>.Get("SMST/UI/ThermalGraph", true);
            action.action = delegate
            {
                Find.WindowStack.Add(new Window_SMSTThermalGraph(this));
            };
            yield return action;
        }
    }
}
