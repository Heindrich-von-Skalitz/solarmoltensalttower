using RimWorld;
using Verse;

namespace SMST
{
    /// <summary>
    /// Keeps the fixed work amount and the stone-free label for the unfinished
    /// frame.  Its stuff is retained only long enough for normal RimWorld
    /// delivery/completion flow; Building_SolarMoltenSaltTower clears it from
    /// the finished building.
    /// </summary>
    public class Frame_SolarTower : Frame
    {
        public override string Label
        {
            get { return def.entityDefToBuild.label + "FrameLabelExtra".Translate(); }
        }
    }
}
