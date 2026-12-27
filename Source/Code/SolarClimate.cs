using System;
using RimWorld;
using UnityEngine;
using Verse;

namespace SMST
{
    /// <summary>
    /// Solar/weather heating efficiency.  Uses the NumPy-generated TrigTable
    /// (sin/cos for exactly -180..180 degrees, one-degree resolution); no
    /// trigonometric functions are evaluated by the CPU.
    ///
    /// 23.5 degrees axial tilt; Jugust 1 (0-based day 15) = +23.5 deg,
    /// Decembary 1 (day 45) = -23.5 deg.  Declination is cosine-shaped.
    /// Seasonal factor = max(0, sin(90 - |latitude - declination|)).
    /// Weather and season are independent factors (multiplied); compound
    /// weather uses the lowest applicable weather factor. Night/eclipse = 0.
    /// Called every 100 ticks by the power comp, not every tick.
    /// </summary>
    public static class SolarClimate
    {
        public const int DaysPerYear = 60;
        public const double AxialTiltDegrees = 23.5;
        public const int JugustFirstDay = 15;   // 0-based day-of-year
        public const int DecembaryFirstDay = 45;
        private const float MinSunGlowForDay = 0.001f;

        public static double DeclinationDegrees(int dayOfYear)
        {
            int d = ((dayOfYear % DaysPerYear) + DaysPerYear) % DaysPerYear;
            // 360/60 = 6 degrees per day, so the angle is an exact integer degree.
            float angleDegrees = 6f * (d - JugustFirstDay);
            return AxialTiltDegrees * TrigTable.CosDegrees(angleDegrees);
        }

        public static float SeasonalEfficiency(double latitudeDegrees, int dayOfYear)
        {
            double declination = DeclinationDegrees(dayOfYear);
            double altitude = 90.0 - Math.Abs(latitudeDegrees - declination);
            if (altitude <= 0.0) return 0f;
            if (altitude > 90.0) altitude = 90.0;
            return Mathf.Clamp01(TrigTable.SinDegrees((float)altitude));
        }

        /// <summary>
        /// Weather multiplier.  Compound weathers take the minimum of every
        /// applicable effect: foggy rain => min(fog .5, rain .7) = .5;
        /// rainy thunderstorm => min(rain .7, thunder .9) = .7.
        /// </summary>
        public static float WeatherMultiplier(WeatherDef weather)
        {
            if (weather == null) return 1f;
            string n = weather.defName;
            float f = 1f;
            if (n == "Clear" || n == "Windy" || n == "Orbit") return 1f;
            if (n == "Fog" || n == "FoggyRain") f = Mathf.Min(f, 0.5f);
            if (n == "BlindFog") f = Mathf.Min(f, 0.1f);
            if (n == "Rain" || n == "RainyThunderstorm" || n == "FoggyRain") f = Mathf.Min(f, 0.7f);
            if (n == "SnowGentle" || n == "SnowHard" || n == "Blizzard") f = Mathf.Min(f, 0.7f);
            if (n == "DryThunderstorm" || n == "RainyThunderstorm") f = Mathf.Min(f, 0.9f);
            if (n == "Overcast") f = Mathf.Min(f, 0.5f);
            if (n == "TorrentialRain" || n == "ToxRain") f = Mathf.Min(f, 0.5f);
            if (n == "Sandstorm") f = Mathf.Min(f, 0.3f);
            if (n == "Underground" || n == "Undercave") f = 0f;
            return Mathf.Clamp01(f);
        }

        public static bool IsEclipse(Map map)
        {
            GameConditionDef eclipse = DefDatabase<GameConditionDef>.GetNamed("Eclipse", false);
            return eclipse != null && map.gameConditionManager.ConditionIsActive(eclipse);
        }

        public static bool IsNight(Map map)
        {
            return GenCelestial.CurCelestialSunGlow(map) <= MinSunGlowForDay;
        }

        public static int DayIndex(Map map)
        {
            return ((GenLocalDate.DayOfYear(map) % DaysPerYear) + DaysPerYear) % DaysPerYear;
        }

        /// <summary>
        /// Heating (and solar collection) efficiency in 0..1.  The current and
        /// next daily seasonal values are linearly interpolated across the
        /// fractional local day; weather is looked up by the active WeatherDef.
        /// Night and eclipse force zero.  Cheap enough to call every 100 ticks.
        /// </summary>
        public static float GetEfficiency(Map map, out float seasonal, out float weather)
        {
            seasonal = 0f;
            weather = 0f;
            if (map == null) return 0f;
            int day = DayIndex(map);
            int nextDay = (day + 1) % DaysPerYear;
            float latitude = Find.WorldGrid.LongLatOf(map.Tile).y;
            float dayFraction = Mathf.Clamp01(GenLocalDate.DayPercent(map));
            seasonal = Mathf.Lerp(SeasonalEfficiency(latitude, day), SeasonalEfficiency(latitude, nextDay), dayFraction);
            weather = WeatherMultiplier(map.weatherManager.curWeather);
            float eff = seasonal * weather;
            if (IsNight(map) || IsEclipse(map)) eff = 0f;
            return Mathf.Clamp01(eff);
        }

        public static float GetEfficiency(Map map)
        {
            float seasonal, weather;
            return GetEfficiency(map, out seasonal, out weather);
        }
    }
}
