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
    /// lookup table: 0 W at and below 250 K, then linearly rising to 1 MW at
    /// 1000 K.  Temperature evolves only through the offline RK4 binary lookup
    /// generated from dT/dt = 3.0 S (1200 - T) - 0.5 T (days). A temperature curve
    /// (one sample per 1,000 game ticks, rolling 10-day window) is exposed in
    /// the inspection panel's thermal graph window.
    /// </summary>
    public class CompPowerPlantSolarTower : CompPowerPlantSolar
    {
        public const int ThermalStateCount = 64;
        public const float WorkingTemperatureKelvin = 1000f; // max-power molten-salt working temperature
        public const int SampleIntervalTicks = 1000;
        public const int HistoryWindowDays = 10;

        private const int HistoryWindowTicks = HistoryWindowDays * 60000;

        private float thermalEfficiency;
        private List<ThermalSample> thermalHistory = new List<ThermalSample>();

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
            UpdateThermalEfficiency();
            base.CompTick();
            RecordSampleIfDue();
        }

        private void UpdateThermalEfficiency()
        {
            if (parent == null || parent.Map == null) return;

            // Do not solve the ODE at runtime.  The offline RK4 table gives
            // the temperature change for this integer K and solar percentage.
            float sunGlow = Mathf.Clamp01(GenCelestial.CurCelestialSunGlow(parent.Map));
            int temperatureIndex = Mathf.Clamp(Mathf.RoundToInt(TemperatureKelvin), 0, 1000);
            int solarPercent = Mathf.Clamp(Mathf.RoundToInt(sunGlow * 100f), 0, 100);
            float nextTemperature = Mathf.Clamp(TemperatureKelvin + ThermalRK4Table.DeltaKelvinPerTick(temperatureIndex, solarPercent), 0f, WorkingTemperatureKelvin);
            thermalEfficiency = Mathf.Clamp01(nextTemperature / WorkingTemperatureKelvin);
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
