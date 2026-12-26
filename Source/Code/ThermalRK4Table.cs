using System;
using System.IO;
using System.Reflection;
using System.Text;
using Verse;

namespace SMST
{
    /// <summary>
    /// Runtime lookup for the offline RK4-integrated temperature ODE.
    /// Binary file: 8-byte magic "SMSTTD01", uint32 rows=1001, uint32 cols=101,
    /// then row-major float32 delta-temperature per 1 game tick.
    /// dT/dt = 3.0 * S * (1200 - T) - 0.5 * T  (t in days, T in K, S in 0..1)
    /// Each cell uses 4 RK4 substeps per tick (h = 1/240000 day).
    /// </summary>
    public static class ThermalRK4Table
    {
        public const int TemperatureCount = 1001;
        public const int SolarCount = 101;
        public const int SubstepsPerTick = 4;
        public const float KChargePerDay = 3.0f;
        public const float KLossPerDay = 0.5f;
        public const float ReservoirTemperatureK = 1200f;
        public const float TickDays = 1f / 60000f;

        private static float[] deltas;
        private static bool loadTried;

        public static float DeltaKelvinPerTick(int temperatureIndex, int solarPercent)
        {
            if (!loadTried) Load();
            if (deltas == null) return 0f;
            if (temperatureIndex < 0) temperatureIndex = 0;
            if (temperatureIndex >= TemperatureCount) temperatureIndex = TemperatureCount - 1;
            if (solarPercent < 0) solarPercent = 0;
            if (solarPercent >= SolarCount) solarPercent = SolarCount - 1;
            return deltas[temperatureIndex * SolarCount + solarPercent];
        }

        private static void Load()
        {
            loadTried = true;
            try
            {
                string assemblyDir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
                string path = Path.GetFullPath(Path.Combine(assemblyDir, "..", "Source", "Data", "thermal_rk4_lookup.bin"));
                byte[] bytes = File.ReadAllBytes(path);
                if (bytes.Length < 16 || Encoding.ASCII.GetString(bytes, 0, 8) != "SMSTTD01")
                    throw new InvalidDataException("Bad thermal RK4 table magic");
                int rows = BitConverter.ToInt32(bytes, 8);
                int cols = BitConverter.ToInt32(bytes, 12);
                if (rows != TemperatureCount || cols != SolarCount || bytes.Length != 16 + rows * cols * 4)
                    throw new InvalidDataException("Unexpected thermal RK4 table shape");
                float[] loaded = new float[rows * cols];
                Buffer.BlockCopy(bytes, 16, loaded, 0, rows * cols * 4);
                deltas = loaded;
            }
            catch (Exception e)
            {
                Log.Error("[SMST] Could not load thermal RK4 lookup binary: " + e.Message);
            }
        }
    }
}
