using HarmonyLib;
using RimWorld;
using System.Linq;
using System.Reflection;
using Verse;

namespace SMST
{
    [StaticConstructorOnStartup]
    internal static class SMSTStartup
    {
        static SMSTStartup()
        {
            ThingDef def = DefDatabase<ThingDef>.GetNamed("SMST_SolarMoltenSaltTower", false);
            if (def == null) return;

            // RimWorld generates the blueprint and frame ThingDefs from the
            // building at startup.  Swap their thingClass so the stone medium
            // never changes work totals or labels.
            if (def.blueprintDef != null)
                def.blueprintDef.thingClass = typeof(Blueprint_Build_SolarTower);
            if (def.frameDef != null)
                def.frameDef.thingClass = typeof(Frame_SolarTower);
            if (def.thingClass != typeof(Building_SolarMoltenSaltTower))
                def.thingClass = typeof(Building_SolarMoltenSaltTower);

            // Frame.WorkToBuild is not virtual in RimWorld 1.7 and takes the
            // chosen stuff's x6 stone multiplier.  A tiny postfix keeps the
            // stone a consumed working medium instead of structural material.
            var harmony = new Harmony("eruth.solarmoltensalttower");
            MethodInfo workGetter = AccessTools.PropertyGetter(typeof(Frame), nameof(Frame.WorkToBuild));
            MethodInfo postfix = typeof(SMSTStartup).GetMethod(nameof(FrameWorkToBuildPostfix), BindingFlags.Static | BindingFlags.NonPublic);
            harmony.Patch(workGetter, postfix: new HarmonyMethod(postfix));
        }

        private static void FrameWorkToBuildPostfix(Frame __instance, ref float __result)
        {
            if (__instance is Frame_SolarTower) __result = 36000f;
        }
    }
}
