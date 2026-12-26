using System.Collections.Generic;
using System.Reflection;
using RimWorld;
using UnityEngine;
using Verse;

namespace SMST
{
    /// <summary>
    /// The Stoneburner backpack carries a one-shot "gift" from the Skalitz
    /// Heinrich Industrial Group: 100 antigrain warhead detonations at the
    /// wearer's position.  It can be triggered from a worn gizmo, or
    /// automatically when its wearer dies.
    /// </summary>
    public class CompStoneburnerBackpack : ThingComp
    {
        private static readonly MethodInfo DetonateMethod = typeof(CompExplosive).GetMethod(
            "Detonate", BindingFlags.Instance | BindingFlags.NonPublic);
        private bool detonating;

        public override IEnumerable<Gizmo> CompGetWornGizmosExtra()
        {
            foreach (Gizmo gizmo in base.CompGetWornGizmosExtra()) yield return gizmo;
            if (detonating || parent == null || parent.Destroyed) yield break;
            Apparel apparel = parent as Apparel;
            if (apparel == null || apparel.Wearer == null || apparel.Wearer.Dead) yield break;

            Command_Action action = new Command_Action();
            action.defaultLabel = "SMST_BackpackDetonate".Translate();
            action.defaultDesc = "SMST_BackpackDetonateDesc".Translate();
            action.icon = ContentFinder<Texture2D>.Get("SMST/UI/StoneburnerDetonate", true);
            action.action = Detonate;
            yield return action;
        }

        public override void Notify_WearerDied()
        {
            base.Notify_WearerDied();
            Detonate();
        }

        private void Detonate()
        {
            if (detonating) return;
            Pawn wearer = (parent as Apparel)?.Wearer;
            Map map = wearer != null ? wearer.MapHeld : parent.MapHeld;
            IntVec3 cell = wearer != null ? wearer.PositionHeld : parent.PositionHeld;
            if (map == null) return;
            detonating = true;

            // "Detonate 100 antigrain warheads at the same point."  Use real
            // Shell_AntigrainWarhead detonations so damage, radius, sound,
            // effects, and shield interactions are exactly vanilla's.
            for (int i = 0; i < 100; i++)
            {
                Thing warhead = ThingMaker.MakeThing(ThingDefOf.Shell_AntigrainWarhead, null);
                GenSpawn.Spawn(warhead, cell, map, Rot4.North, WipeMode.VanishOrMoveAside);
                CompExplosive explosive = warhead.TryGetComp<CompExplosive>();
                if (explosive != null && DetonateMethod != null)
                {
                    DetonateMethod.Invoke(explosive, new object[] { map, true });
                }
            }

            if (parent != null && !parent.Destroyed) parent.Destroy(DestroyMode.Vanish);
        }
    }
}
