using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Microsoft.Xna.Framework.Graphics;
using System.Text.Json;
using StardewModdingAPI;
using StardewModdingAPI.Events;
using StardewValley;
using StardewValley.GameData.Buildings;
using StardewValley.GameData.FarmAnimals;
using xTile;

namespace RobinExpanded
{
    internal sealed class LoadPatch
    {
        public string Name;
        public string Target;
        public string FromFile;
        public bool RequiresGreenhouseUpgrade;
    }

    internal sealed class ModEntry : Mod
    {
        private const string BuildingsAsset = "Data/Buildings";
        private const string FarmAnimalsAsset = "Data/FarmAnimals";

        private List<LoadPatch> LoadPatches = new List<LoadPatch>();
        private Dictionary<string, BuildingData> BuildingEntries = new Dictionary<string, BuildingData>();

        public override void Entry(IModHelper helper)
        {
            this.LoadDefinitions();
            helper.Events.Content.AssetRequested += this.OnAssetRequested;
            helper.Events.GameLoop.SaveLoaded += this.OnSaveLoaded;
            helper.Events.GameLoop.DayStarted += this.OnDayStarted;
            helper.ConsoleCommands.Add(
                "robinexpanded",
                "Run Robin Expanded diagnostics. Usage: robinexpanded diagnose",
                this.OnConsoleCommand
            );

            this.Monitor.Log(
                $"Integrated SMAPI code loaded. Registered {this.LoadPatches.Count} asset loads and {this.BuildingEntries.Count} building definitions.",
                LogLevel.Info
            );
        }

        private void LoadDefinitions()
        {
            string contentPath = Path.Combine(this.Helper.DirectoryPath, "content.json");
            try
            {
                using (JsonDocument content = JsonDocument.Parse(File.ReadAllText(contentPath)))
                {
                    if (!content.RootElement.TryGetProperty("Changes", out JsonElement changes)
                        || changes.ValueKind != JsonValueKind.Array)
                        throw new InvalidDataException("content.json has no Changes array.");

                    foreach (JsonElement change in changes.EnumerateArray())
                    {
                        string action = change.TryGetProperty("Action", out JsonElement actionElement) ? actionElement.GetString() : null;
                        string targetValue = change.TryGetProperty("Target", out JsonElement targetElement) ? targetElement.GetString() : null;
                        string target = this.ResolveModId(targetValue);
                        string logName = change.TryGetProperty("LogName", out JsonElement logElement)
                            ? logElement.GetString()
                            : action ?? "Unnamed content change";

                        if (string.Equals(action, "Load", StringComparison.OrdinalIgnoreCase))
                        {
                            string fromFile = change.TryGetProperty("FromFile", out JsonElement fileElement) ? fileElement.GetString() : null;
                            if (string.IsNullOrWhiteSpace(target) || string.IsNullOrWhiteSpace(fromFile))
                                throw new InvalidDataException($"Load patch '{logName}' is missing Target or FromFile.");

                            this.LoadPatches.Add(new LoadPatch
                            {
                                Name = logName,
                                Target = target,
                                FromFile = fromFile.Replace('/', Path.DirectorySeparatorChar),
                                RequiresGreenhouseUpgrade = string.Equals(target, "Maps/Greenhouse", StringComparison.OrdinalIgnoreCase)
                            });
                        }
                        else if (string.Equals(action, "EditData", StringComparison.OrdinalIgnoreCase)
                            && string.Equals(target, BuildingsAsset, StringComparison.OrdinalIgnoreCase))
                        {
                            // Building records are deserialized by SMAPI's game-aware JSON loader below.
                            if (!change.TryGetProperty("Entries", out JsonElement entries) || entries.ValueKind != JsonValueKind.Object)
                                throw new InvalidDataException($"EditData patch '{logName}' has no Entries object.");
                        }
                        else
                        {
                            this.Monitor.Log($"Unsupported content.json action '{action}' for '{target}'.", LogLevel.Warn);
                        }
                    }
                }

                this.BuildingEntries = this.Helper.ModContent.Load<Dictionary<string, BuildingData>>("assets/data/buildings.json");
                foreach (BuildingData building in this.BuildingEntries.Values)
                {
                    if (building.Name != null && building.Name.StartsWith("{{i18n:", StringComparison.Ordinal))
                        building.Name = this.ResolveTranslationToken(building.Name);
                    if (building.Description != null && building.Description.StartsWith("{{i18n:", StringComparison.Ordinal))
                        building.Description = this.ResolveTranslationToken(building.Description);
                }
            }
            catch (Exception ex)
            {
                this.Monitor.Log($"Couldn't load Robin Expanded content definitions: {ex}", LogLevel.Error);
                this.LoadPatches.Clear();
                this.BuildingEntries.Clear();
            }
        }

        private string ResolveModId(string value)
        {
            return value?.Replace("{{ModId}}", this.ModManifest.UniqueID, StringComparison.Ordinal);
        }

        private string ResolveTranslationToken(string value)
        {
            const string prefix = "{{i18n:";
            if (value == null || !value.StartsWith(prefix, StringComparison.Ordinal) || !value.EndsWith("}}", StringComparison.Ordinal))
                return value;

            string key = value.Substring(prefix.Length, value.Length - prefix.Length - 2);
            return this.Helper.Translation.Get(key).ToString();
        }

        private void OnAssetRequested(object sender, AssetRequestedEventArgs e)
        {
            foreach (LoadPatch patch in this.LoadPatches)
            {
                if (!e.NameWithoutLocale.IsEquivalentTo(patch.Target))
                    continue;

                if (patch.RequiresGreenhouseUpgrade && !this.IsGreenhouseUpgradeBuilt())
                    continue;

                string extension = Path.GetExtension(patch.FromFile);
                if (string.Equals(extension, ".png", StringComparison.OrdinalIgnoreCase))
                    e.LoadFromModFile<Texture2D>(patch.FromFile, AssetLoadPriority.Medium);
                else if (string.Equals(extension, ".tbin", StringComparison.OrdinalIgnoreCase)
                    || string.Equals(extension, ".tmx", StringComparison.OrdinalIgnoreCase))
                    e.LoadFromModFile<Map>(patch.FromFile, AssetLoadPriority.Medium);
                else
                    this.Monitor.Log($"Unsupported asset file type in content.json: {patch.FromFile}", LogLevel.Warn);
            }

            if (e.NameWithoutLocale.IsEquivalentTo(BuildingsAsset) && this.BuildingEntries.Count > 0)
            {
                e.Edit(asset =>
                {
                    IDictionary<string, BuildingData> data = asset.AsDictionary<string, BuildingData>().Data;
                    foreach (KeyValuePair<string, BuildingData> entry in this.BuildingEntries)
                        data[entry.Key] = entry.Value;
                });
            }
        }

        private void OnSaveLoaded(object sender, SaveLoadedEventArgs e)
        {
            this.ApplyExpandedGreenhouseMap();
            this.RunDiagnostics("automatic SaveLoaded");
        }

        private void OnDayStarted(object sender, DayStartedEventArgs e)
        {
            this.ApplyExpandedGreenhouseMap();
        }

        private bool IsGreenhouseUpgradeBuilt()
        {
            if (!Context.IsWorldReady) return false;
            string id = this.ModManifest.UniqueID + "_GreenhouseUpgrade";
            return Game1.getFarm().buildings.Any(building => string.Equals(building.buildingType.Value, id, StringComparison.OrdinalIgnoreCase));
        }

        private void ApplyExpandedGreenhouseMap()
        {
            if (!this.IsGreenhouseUpgradeBuilt()) return;
            try
            {
                this.Helper.GameContent.InvalidateCache("Maps/Greenhouse");
                var greenhouse = Game1.getLocationFromName("Greenhouse");
                if (greenhouse != null) greenhouse.map = this.Helper.GameContent.Load<Map>("Maps/Greenhouse");
                this.Monitor.Log("Applied expanded greenhouse map without replacing the shared Greenhouse location.", LogLevel.Info);
            }
            catch (Exception ex) { this.Monitor.Log($"Couldn't apply expanded greenhouse map: {ex}", LogLevel.Error); }
        }

        private void OnConsoleCommand(string command, string[] args)
        {
            if (args.Length > 0 && !string.Equals(args[0], "diagnose", StringComparison.OrdinalIgnoreCase))
            {
                this.Monitor.Log("Usage: robinexpanded diagnose", LogLevel.Info);
                return;
            }

            this.RunDiagnostics("manual console command");
        }

        private void RunDiagnostics(string trigger)
        {
            List<string> checks = new List<string>();
            int passed = 0;
            int warnings = 0;

            void AddCheck(string name, bool ok, string detail)
            {
                if (ok)
                    passed++;
                else
                    warnings++;
                checks.Add($"[{(ok ? "PASS" : "WARN")}] {name}: {detail}");
            }

            string diagnosticsFolder = Path.Combine(this.Helper.DirectoryPath, "diagnostics");
            try
            {
                Directory.CreateDirectory(diagnosticsFolder);
                AddCheck("Diagnostics folder", true, diagnosticsFolder);
            }
            catch (Exception ex)
            {
                AddCheck("Diagnostics folder", false, ex.Message);
            }

            string contentPath = Path.Combine(this.Helper.DirectoryPath, "content.json");
            bool contentExists = File.Exists(contentPath);
            AddCheck("content.json", contentExists, contentExists ? "found" : "missing");
            AddCheck("Content definitions", this.BuildingEntries.Count == 3 && this.LoadPatches.Count >= 6,
                $"loaded {this.BuildingEntries.Count} building entries and {this.LoadPatches.Count} asset loads");

            Dictionary<string, BuildingData> buildings = null;
            Dictionary<string, FarmAnimalData> animals = null;

            try
            {
                buildings = this.Helper.GameContent.Load<Dictionary<string, BuildingData>>(BuildingsAsset);
                AddCheck("Effective Data/Buildings", buildings != null, $"loaded {buildings?.Count ?? 0} entries");
                this.Helper.Data.WriteJsonFile("diagnostics/Data_Buildings.json", buildings);
            }
            catch (Exception ex)
            {
                AddCheck("Effective Data/Buildings", false, ex.Message);
            }

            try
            {
                animals = this.Helper.GameContent.Load<Dictionary<string, FarmAnimalData>>(FarmAnimalsAsset);
                AddCheck("Effective Data/FarmAnimals", animals != null, $"loaded {animals?.Count ?? 0} entries");
                this.Helper.Data.WriteJsonFile("diagnostics/Data_FarmAnimals.json", animals);
            }
            catch (Exception ex)
            {
                AddCheck("Effective Data/FarmAnimals", false, ex.Message);
            }

            this.CheckFileAndAsset("Grand Barn exterior", "assets/buildings/GrandBarn.png",
                "Mods/" + this.ModManifest.UniqueID + "/GrandBarn", true, checks, AddCheck);
            this.CheckFileAndAsset("Roosthaven Coop exterior", "assets/buildings/RoosthavenCoop.png",
                "Mods/" + this.ModManifest.UniqueID + "/RoosthavenCoop", true, checks, AddCheck);
            this.CheckFileAndAsset("Grand Barn interior", "assets/maps/GrandBarn.tbin",
                "Maps/" + this.ModManifest.UniqueID + "_GrandBarn", false, checks, AddCheck);
            this.CheckFileAndAsset("Roosthaven Coop interior", "assets/maps/RoosthavenCoop.tbin",
                "Maps/" + this.ModManifest.UniqueID + "_RoosthavenCoop", false, checks, AddCheck);
            this.CheckFileAndAsset("Expanded Greenhouse exterior", "assets/buildings/Greenhouse.png",
                "Mods/" + this.ModManifest.UniqueID + "/Greenhouse", true, checks, AddCheck);
            this.CheckFileAndAsset("Expanded Greenhouse interior", "assets/maps/Greenhouse.tbin",
                "Maps/Greenhouse", false, checks, AddCheck);

            if (buildings != null)
            {
                this.CheckBuilding("Grand Barn", this.ModManifest.UniqueID + "_GrandBarn", "Deluxe Barn", "Barn", buildings, checks, AddCheck);
                this.CheckBuilding("Roosthaven Coop", this.ModManifest.UniqueID + "_RoosthavenCoop", "Deluxe Coop", "Coop", buildings, checks, AddCheck);

                if (animals != null)
                {
                    this.CheckAnimalCompatibility("Grand Barn", this.ModManifest.UniqueID + "_GrandBarn", "Barn", buildings, animals, checks, AddCheck);
                    this.CheckAnimalCompatibility("Roosthaven Coop", this.ModManifest.UniqueID + "_RoosthavenCoop", "Coop", buildings, animals, checks, AddCheck);
                }
            }

            string generatedAt = DateTimeOffset.Now.ToString("O");
            string saveName = Context.IsWorldReady ? Constants.SaveFolderName : null;
            string reportText =
                "Robin Expanded diagnostics\n" +
                $"Generated: {generatedAt}\n" +
                $"Trigger: {trigger}\n" +
                $"SMAPI: {Constants.ApiVersion}\n" +
                $"Save loaded: {Context.IsWorldReady}\n" +
                $"Save folder: {saveName ?? "(none)"}\n" +
                $"Checks passed: {passed}\n" +
                $"Warnings: {warnings}\n\n" +
                string.Join("\n", checks) + "\n";

            try
            {
                File.WriteAllText(Path.Combine(diagnosticsFolder, "latest_report.txt"), reportText);
                this.Helper.Data.WriteJsonFile("diagnostics/latest_report.json", new
                {
                    generatedAt,
                    trigger,
                    smapiVersion = Constants.ApiVersion,
                    saveLoaded = Context.IsWorldReady,
                    saveFolder = saveName,
                    passed,
                    warnings,
                    checks
                });
                this.Monitor.Log($"Diagnostics finished: {passed} passed, {warnings} warnings. Report saved in diagnostics/.", warnings > 0 ? LogLevel.Warn : LogLevel.Info);
            }
            catch (Exception ex)
            {
                this.Monitor.Log($"Diagnostics ran, but the report couldn't be written: {ex}", LogLevel.Error);
            }
        }

        private void CheckFileAndAsset(
            string label,
            string relativePath,
            string assetName,
            bool isTexture,
            List<string> checks,
            Action<string, bool, string> addCheck
        )
        {
            string fullPath = Path.Combine(this.Helper.DirectoryPath, relativePath.Replace('/', Path.DirectorySeparatorChar));
            bool exists = File.Exists(fullPath);
            addCheck(label + " file", exists, exists ? relativePath : "missing " + relativePath);
            if (!exists)
                return;

            try
            {
                if (isTexture)
                {
                    Texture2D texture = this.Helper.GameContent.Load<Texture2D>(assetName);
                    addCheck(label + " asset load", texture != null,
                        texture == null ? "asset returned null" : $"{texture.Width}x{texture.Height}");
                }
                else
                {
                    Map map = this.Helper.GameContent.Load<Map>(assetName);
                    addCheck(label + " asset load", map != null,
                        map == null ? "asset returned null" : $"{map.Layers.Count} map layers");
                }
            }
            catch (Exception ex)
            {
                addCheck(label + " asset load", false, ex.Message);
            }
        }

        private void CheckBuilding(
            string label,
            string id,
            string expectedUpgrade,
            string occupantType,
            IDictionary<string, BuildingData> buildings,
            List<string> checks,
            Action<string, bool, string> addCheck
        )
        {
            if (!buildings.TryGetValue(id, out BuildingData data))
            {
                addCheck(label + " registration", false, $"'{id}' missing from effective Data/Buildings");
                return;
            }

            addCheck(label + " registration", true, $"'{id}' is present");
            addCheck(label + " upgrade target",
                string.Equals(data.BuildingToUpgrade, expectedUpgrade, StringComparison.OrdinalIgnoreCase),
                $"BuildingToUpgrade = '{data.BuildingToUpgrade ?? "(null)"}'; expected '{expectedUpgrade}'");
            bool accepts = data.ValidOccupantTypes != null && data.ValidOccupantTypes.Contains(occupantType);
            addCheck(label + " animal housing type", accepts,
                $"ValidOccupantTypes = [{string.Join(", ", data.ValidOccupantTypes ?? new List<string>())}]");
            addCheck(label + " AnimalHouse map type",
                string.Equals(data.IndoorMapType, "StardewValley.AnimalHouse", StringComparison.Ordinal),
                $"IndoorMapType = '{data.IndoorMapType ?? "(null)"}'");
            addCheck(label + " capacity", Convert.ToInt32(data.MaxOccupants) >= 20, $"MaxOccupants = {data.MaxOccupants}");
        }

        private void CheckAnimalCompatibility(
            string label,
            string buildingId,
            string houseType,
            IDictionary<string, BuildingData> buildings,
            IDictionary<string, FarmAnimalData> animals,
            List<string> checks,
            Action<string, bool, string> addCheck
        )
        {
            if (!buildings.TryGetValue(buildingId, out BuildingData customBuilding))
                return;

            List<string> compatible = new List<string>();
            List<string> incompatible = new List<string>();

            foreach (KeyValuePair<string, FarmAnimalData> pair in animals)
            {
                FarmAnimalData animal = pair.Value;
                if (!string.Equals(animal.House, houseType, StringComparison.OrdinalIgnoreCase))
                    continue;

                string required = animal.RequiredBuilding;
                bool requirementMet = string.IsNullOrWhiteSpace(required)
                    || this.IsUpgradeOf(buildingId, required, buildings);

                if (requirementMet)
                    compatible.Add(pair.Key);
                else
                    incompatible.Add(pair.Key + " requires " + required);
            }

            addCheck(label + " animal purchase requirements", incompatible.Count == 0,
                "compatible: " + (compatible.Count == 0 ? "(none found)" : string.Join(", ", compatible))
                + (incompatible.Count == 0 ? "" : "; incompatible: " + string.Join(", ", incompatible)));
        }

        private bool IsUpgradeOf(string candidate, string required, IDictionary<string, BuildingData> buildings)
        {
            if (string.Equals(candidate, required, StringComparison.OrdinalIgnoreCase))
                return true;

            HashSet<string> visited = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            string current = candidate;

            while (visited.Add(current) && buildings.TryGetValue(current, out BuildingData data)
                && !string.IsNullOrWhiteSpace(data.BuildingToUpgrade))
            {
                current = data.BuildingToUpgrade;
                if (string.Equals(current, required, StringComparison.OrdinalIgnoreCase))
                    return true;
            }

            return false;
        }
    }
}
