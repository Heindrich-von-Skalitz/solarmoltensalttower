using System.Linq;
using RimWorld;
using UnityEngine;
using Verse;

namespace SMST
{
    /// <summary>
    /// The raw stone chunks selected at build time are only a consumed working
    /// medium (molten salt).  They must not turn the finished tower into a
    /// "granite" building: after construction the chosen stuff is cleared so
    /// label, hit points, beauty and deconstruction yields use the fixed
    /// building definition only.  The graphic is always the same fixed
    /// Graphic_Single, independent of the selected stone type.
    /// </summary>
    public class Building_SolarMoltenSaltTower : Building
    {
        private string smstSourceStoneDefName;

        /// <summary>The stone selected as the consumed molten-salt medium, remembered for the cooled receiver material.</summary>
        public string SourceStoneDefName
        {
            get { return smstSourceStoneDefName; }
        }

        public override void PostMake()
        {
            base.PostMake();
            if (Stuff != null)
            {
                smstSourceStoneDefName = Stuff.defName;
                SetStuffDirect(null);
                // base.PostMake used the stone-multiplied max HP and the stat
                // worker cached it for a few ticks.  Drop that cached value,
                // then restore the fixed 1,800 HP of the actual tower.
                foreach (StatDef stat in DefDatabase<StatDef>.AllDefs)
                {
                    stat.Worker.ClearCacheForThing(this);
                }
                HitPoints = Mathf.RoundToInt(def.GetStatValueAbstract(StatDefOf.MaxHitPoints, null));
            }
        }
    }
}
