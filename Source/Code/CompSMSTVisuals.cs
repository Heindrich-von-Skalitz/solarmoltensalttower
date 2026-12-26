using System;
using RimWorld;
using UnityEngine;
using Verse;

namespace SMST
{
    /// <summary>
    /// Selects one of 64 thermal-storage overlays.  Both the receiver at the
    /// tower top and the hot tank at the lower left are driven by the same
    /// thermodynamic efficiency state, so the overlay index is a single
    /// 0..63 value: 0 = cold/empty, 63 = 1000 K/full output.
    /// </summary>
    public class CompSMSTVisuals : ThingComp
    {
        public const int StateCount = CompPowerPlantSolarTower.ThermalStateCount;
        private const float OverlayWidth = 3.9f;
        private const float OverlayHeight = 7.8f;

        // Overlay crop box in master-art tile coordinates is (3.55,3.95)-(7.45,11.75).
        // Its centre (5.50,7.85) is (-1.00, -1.35) tiles from the building centre.
        // Texture y grows toward map south, hence the negative z offset.
        private static readonly Vector2 OverlayDrawSize = new Vector2(OverlayWidth, OverlayHeight);
        private static readonly Vector3 OverlayOffset = new Vector3(-1.0f, 0.035f, -1.35f);

        private int thermalState = -1;
        private CompPowerPlantSolarTower thermal;
        private Graphic overlayGraphic;
        private string overlayPath;
        private bool missingGraphicLogged;

        public int ThermalState { get { return thermalState; } }

        private void RefreshReferences()
        {
            if (parent == null) return;
            if (thermal == null) thermal = parent.GetComp<CompPowerPlantSolarTower>();
        }

        public override void PostSpawnSetup(bool respawnAfterLoad)
        {
            base.PostSpawnSetup(respawnAfterLoad);
            RefreshReferences();
            thermalState = thermal == null ? 0 : thermal.ThermalStateIndex;
            EnsureOverlayGraphic();
        }

        public override void CompTick()
        {
            base.CompTick();
            if (parent == null || !parent.Spawned) return;
            if (thermal == null) RefreshReferences();
            int wanted = thermal == null ? 0 : thermal.ThermalStateIndex;
            if (wanted == thermalState) return;
            thermalState = wanted;
            EnsureOverlayGraphic();
        }

        private void EnsureOverlayGraphic()
        {
            string wanted = "SMST/Things/Building/States/SMST_S" + thermalState.ToString("D2");
            if (overlayPath == wanted && overlayGraphic != null) return;
            overlayPath = wanted;
            try
            {
                overlayGraphic = GraphicDatabase.Get<Graphic_Single>(
                    wanted, ShaderDatabase.Transparent, OverlayDrawSize, Color.white);
            }
            catch (Exception e)
            {
                overlayGraphic = null;
                if (!missingGraphicLogged)
                {
                    missingGraphicLogged = true;
                    Log.Error("[SMST] Could not load thermal state texture " + wanted + ": " + e.Message);
                }
            }
        }

        public override void PostDraw()
        {
            base.PostDraw();
            if (overlayGraphic == null || parent == null || !parent.Spawned) return;
            // Emissive overlay, alpha-blended above the static base building.
            // Both the receiver and the hot tank are encoded in this one texture.
            overlayGraphic.Draw(parent.DrawPos + OverlayOffset, parent.Rotation, parent, 0f);
        }
    }
}
