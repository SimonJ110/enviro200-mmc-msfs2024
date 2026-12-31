"""Shared folder locations. Everything under WORK is private and ignored by git.

Set BUS_WORK to use a different folder. Expected contents:
  WORK/omsi         the extracted OMSI 2 bus archive (contains Vehicles/)
  WORK/sdk_blender  a copy of "MSFS 2024 SDK/Tools/Blender" (contains addons/ and modules/)
"""
import os
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.abspath(os.environ.get("BUS_WORK", os.path.join(REPO, "work")))
OMSI = os.path.join(WORK, "omsi")
VEHICLE = os.path.join(OMSI, "Vehicles", "V3D - Enviro 200 MMC", "")
SDK_BLENDER = os.path.join(WORK, "sdk_blender")
STAGE1 = os.path.join(WORK, "stage1", "")
STAGE2 = os.path.join(WORK, "stage2", "")
SOUNDS = os.path.join(WORK, "sounds", "")
PREVIEW = os.path.join(WORK, "preview", "")
STAGE1_BLEND = STAGE1 + "Enviro200MMC_115_stage1.blend"
DRIVETRAIN = os.path.join(REPO, "src", "BUS_Drivetrain.xml")
