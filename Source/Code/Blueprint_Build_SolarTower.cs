using RimWorld;
using Verse;

namespace SMST
{
    /// <summary>
    /// Construction still asks for 100 units of any Stony stuff (stone blocks)
    /// through RimWorld's native stuff selection, but stone must not multiply
    /// the work: the working medium is consumed, the tower stays a fixed-work
    /// steel-and-components building.  Its label also avoids the "Granite ..."
    /// prefix.
    /// </summary>
    public class Blueprint_Build_SolarTower : Blueprint_Build
    {
        protected override float WorkTotal
        {
            get { return 36000f; }
        }

        public override string Label
        {
            get { return EntityToBuild().label + "BlueprintLabelExtra".Translate(); }
        }
    }
}
