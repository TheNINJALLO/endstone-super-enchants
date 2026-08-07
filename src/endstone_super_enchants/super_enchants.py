from typing import Optional, List

from endstone.plugin import Plugin
from endstone.command import Command, CommandSender
from endstone import Player  # type: ignore

MAX_LEVEL = 32767
REQUIRED_TAG = "opsec"

# All 33 enchantment constants from endstone.enchantments.Enchantment
# Using minecraft:-prefixed string IDs for add_enchant(id, level, force)
ENCHANT_IDS: List[str] = [
    "minecraft:protection",
    "minecraft:fire_protection",
    "minecraft:blast_protection",
    "minecraft:projectile_protection",
    "minecraft:thorns",
    "minecraft:unbreaking",
    "minecraft:mending",
    "minecraft:feather_falling",
    "minecraft:depth_strider",
    "minecraft:frost_walker",
    "minecraft:soul_speed",
    "minecraft:swift_sneak",
    "minecraft:respiration",
    "minecraft:aqua_affinity",
    "minecraft:sharpness",
    "minecraft:smite",
    "minecraft:bane_of_arthropods",
    "minecraft:knockback",
    "minecraft:fire_aspect",
    "minecraft:looting",
    "minecraft:breach",
    "minecraft:density",
    "minecraft:efficiency",
    "minecraft:silk_touch",
    "minecraft:fortune",
    "minecraft:power",
    "minecraft:punch",
    "minecraft:flame",
    "minecraft:infinity",
    "minecraft:multishot",
    "minecraft:quick_charge",
    "minecraft:piercing",
    "minecraft:loyalty",
    "minecraft:riptide",
    "minecraft:channeling",
    "minecraft:impaling",
    "minecraft:luck_of_the_sea",
    "minecraft:lure",
    "minecraft:wind_burst",
    "minecraft:vanishing",
    "minecraft:binding",
]

# Bedrock numeric IDs — used in /give NBT for enchanted books
BEDROCK_ENCHANT_NUMERIC: dict[str, int] = {
    "minecraft:protection": 0,
    "minecraft:fire_protection": 1,
    "minecraft:feather_falling": 2,
    "minecraft:blast_protection": 3,
    "minecraft:projectile_protection": 4,
    "minecraft:respiration": 5,
    "minecraft:aqua_affinity": 6,
    "minecraft:thorns": 7,
    "minecraft:depth_strider": 8,
    "minecraft:frost_walker": 9,
    "minecraft:binding": 10,
    "minecraft:sharpness": 11,
    "minecraft:smite": 12,
    "minecraft:bane_of_arthropods": 13,
    "minecraft:knockback": 14,
    "minecraft:fire_aspect": 15,
    "minecraft:looting": 16,
    "minecraft:efficiency": 17,
    "minecraft:silk_touch": 18,
    "minecraft:unbreaking": 19,
    "minecraft:fortune": 20,
    "minecraft:power": 21,
    "minecraft:punch": 22,
    "minecraft:flame": 23,
    "minecraft:infinity": 24,
    "minecraft:luck_of_the_sea": 25,
    "minecraft:lure": 26,
    "minecraft:loyalty": 27,
    "minecraft:impaling": 28,
    "minecraft:riptide": 29,
    "minecraft:channeling": 30,
    "minecraft:multishot": 31,
    "minecraft:piercing": 32,
    "minecraft:quick_charge": 33,
    "minecraft:mending": 34,
    "minecraft:vanishing": 35,
    "minecraft:soul_speed": 36,
    "minecraft:swift_sneak": 37,
    "minecraft:wind_burst": 38,
    "minecraft:density": 39,
    "minecraft:breach": 40,
}


def _clamp(n: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, n))


def _has_tag(p: Player, tag: str) -> bool:
    try:
        tags = getattr(p, "scoreboard_tags", None)
        if tags and isinstance(tags, (list, tuple, set)):
            return tag in tags
    except Exception:
        pass
    try:
        score_tag = getattr(p, "score_tag", "")
        if isinstance(score_tag, str) and score_tag:
            return score_tag == tag
    except Exception:
        pass
    return False


def _is_authorized(sender) -> bool:
    return isinstance(sender, Player) and _has_tag(sender, REQUIRED_TAG)


def _is_empty_item(item) -> bool:
    if item is None:
        return True
    try:
        t = getattr(item, "type", None)
        if t is None:
            return True
        type_id = getattr(t, "id", t)
        if type_id in (None, "", "minecraft:air", "air"):
            return True
    except Exception:
        pass
    try:
        amt = getattr(item, "amount", None)
        if amt is not None and int(amt) <= 0:
            return True
    except Exception:
        pass
    return False


def _normalize_enchant_id(raw: str) -> str:
    """Normalize user input to minecraft:-prefixed enchant ID."""
    s = raw.strip().lower()
    if ":" not in s:
        s = f"minecraft:{s}"
    return s


class SuperEnchantsPlugin(Plugin):
    """
    super_enchants — slash commands, tag-gated

      /op_enchant <enchant|all> <level> [player]
      /op_enchant_armor <enchant|all> <level> [player]
      /strip_enchants [player]
      /strip_enchants_armor [player]
      /op_book <enchant|all> <level> [count]
    """

    api_version = "0.11"
    version = "3.1.0"
    description = f"Slash-command enchants up to {MAX_LEVEL}; enchanted books; tag '{REQUIRED_TAG}' required."
    authors = ["TheN1NJ4LL0"]

    commands = {
        "op_enchant": {
            "description": "Apply enchantment(s) to held item (force, ignores item type)",
            "usages": [
                "/op_enchant <enchant: str> <level: int>",
                "/op_enchant <enchant: str> <level: int> <player: str>",
            ],
        },
        "op_enchant_armor": {
            "description": "Apply enchantment(s) to all worn armor (force, ignores item type)",
            "usages": [
                "/op_enchant_armor <enchant: str> <level: int>",
                "/op_enchant_armor <enchant: str> <level: int> <player: str>",
            ],
        },
        "strip_enchants": {
            "description": "Remove all enchantments from held item",
            "usages": [
                "/strip_enchants",
                "/strip_enchants <player: str>",
            ],
        },
        "strip_enchants_armor": {
            "description": "Remove all enchantments from all worn armor",
            "usages": [
                "/strip_enchants_armor",
                "/strip_enchants_armor <player: str>",
            ],
        },
        "op_book": {
            "description": "Give an enchanted book with stored enchantments",
            "usages": [
                "/op_book <enchant: str> <level: int>",
                "/op_book <enchant: str> <level: int> <count: int>",
            ],
        },
    }

    # ----------------------- inventory helpers -----------------------

    def _find_target_player(self, sender: Player, name: Optional[str]) -> Optional[Player]:
        if name:
            p = self.server.get_player(name)
            if not p:
                sender.send_message(f"§cPlayer '{name}' not found.")
                return None
            return p
        return sender

    def _get_hand_item(self, p: Player):
        inv = p.inventory
        try:
            return inv.item_in_main_hand
        except AttributeError:
            slot = getattr(inv, "held_item_slot", None)
            return inv.get_item(slot) if slot is not None and hasattr(inv, "get_item") else None

    def _set_hand_item(self, p: Player, new_item) -> None:
        inv = p.inventory
        try:
            inv.item_in_main_hand = new_item
        except AttributeError:
            slot = getattr(inv, "held_item_slot", None)
            if slot is not None and hasattr(inv, "set_item"):
                inv.set_item(slot, new_item)

    def _armor_pieces(self, p: Player):
        inv = p.inventory
        return [
            ("helmet", getattr(inv, "helmet", None)),
            ("chestplate", getattr(inv, "chestplate", None)),
            ("leggings", getattr(inv, "leggings", None)),
            ("boots", getattr(inv, "boots", None)),
        ]

    def _set_armor_piece(self, p: Player, slot_name: str, item) -> None:
        setattr(p.inventory, slot_name, item)

    # ----------------------- enchant application ----------------------

    def _apply_enchants_to_item(self, item, which: str, level: int) -> int:
        """
        Apply enchants using ItemMeta.add_enchant(id, level, force=True).
        Uses minecraft:-prefixed string IDs. force=True bypasses item-type
        restrictions so any enchant can be applied to any item.
        Falls back to NBT if ItemMeta fails.
        """
        if _is_empty_item(item):
            return 0

        level = _clamp(level, 1, MAX_LEVEL)

        # Determine which enchants to apply
        if which.lower() == "all":
            ids_to_apply = list(ENCHANT_IDS)
        else:
            ids_to_apply = [_normalize_enchant_id(which)]

        # --- Strategy 1: ItemMeta.add_enchant with force=True ---
        applied = 0
        try:
            meta = item.item_meta
            for ench_id in ids_to_apply:
                try:
                    if meta.add_enchant(ench_id, level, True):
                        applied += 1
                except Exception:
                    pass
            item.set_item_meta(meta)
        except Exception:
            pass

        if applied > 0:
            return applied

        # --- Strategy 2: NBT ench tag (dict-style CompoundTag API) ---
        try:
            return self._apply_enchants_via_nbt(item, ids_to_apply, level)
        except Exception:
            pass

        return 0

    def _apply_enchants_via_nbt(self, item, ids_to_apply: list, level: int) -> int:
        """
        Apply enchants by directly writing the NBT 'ench' tag using
        dict-style CompoundTag and list-style ListTag.
        """
        from endstone.nbt import CompoundTag, ListTag, ShortTag

        nbt = item.nbt
        if nbt is None:
            nbt = CompoundTag()

        # Get existing ench list or create new one
        ench_list = nbt.get("ench", None)
        if ench_list is None or not isinstance(ench_list, ListTag):
            ench_list = ListTag()

        # Collect existing enchant IDs to update levels on dupes
        existing_ids: dict[int, int] = {}
        try:
            for i in range(len(ench_list)):
                entry = ench_list[i]
                eid_tag = entry.get("id", None)
                if eid_tag is not None:
                    eid_val = eid_tag.value if hasattr(eid_tag, "value") else int(eid_tag)
                    existing_ids[eid_val] = i
        except Exception:
            pass

        applied = 0
        for ench_id in ids_to_apply:
            numeric_id = BEDROCK_ENCHANT_NUMERIC.get(ench_id)
            if numeric_id is None:
                continue

            if numeric_id in existing_ids:
                # Update existing entry's level
                try:
                    idx = existing_ids[numeric_id]
                    ench_list[idx]["lvl"] = ShortTag(level)
                    applied += 1
                except Exception:
                    pass
            else:
                # Add new entry
                entry = CompoundTag()
                entry["id"] = ShortTag(numeric_id)
                entry["lvl"] = ShortTag(level)
                try:
                    ench_list.append(entry)
                    existing_ids[numeric_id] = len(existing_ids)
                    applied += 1
                except Exception:
                    pass

        nbt["ench"] = ench_list
        item.nbt = nbt
        return applied

    def _strip_enchants_from_item(self, item) -> int:
        """Remove all enchants from an item."""
        if _is_empty_item(item):
            return 0

        count = 0

        # Try ItemMeta first
        try:
            meta = item.item_meta
            enchants = getattr(meta, "enchants", None)
            if isinstance(enchants, dict):
                count = len(enchants)
            try:
                meta.remove_enchants()
            except Exception:
                if isinstance(enchants, dict):
                    for k in list(enchants.keys()):
                        try:
                            ench_id = getattr(k, "id", k)
                            meta.remove_enchant(ench_id)
                        except Exception:
                            pass
            item.set_item_meta(meta)
        except Exception:
            pass

        # Also clear NBT ench tag
        try:
            from endstone.nbt import ListTag
            nbt = item.nbt
            if nbt is not None:
                existing = nbt.get("ench", None)
                if existing is not None:
                    if count == 0:
                        count = len(existing)
                    nbt["ench"] = ListTag()
                    item.nbt = nbt
        except Exception:
            pass

        return count

    # ----------------------- enchanted books --------------------------

    def _give_enchanted_book(self, player: Player, which: str, level: int, count: int) -> int:
        """Create an enchanted book via ItemStack + add_enchant and give to player."""
        from endstone.inventory import ItemStack

        level = _clamp(level, 1, MAX_LEVEL)
        count = max(1, min(64, int(count)))

        if which.lower() == "all":
            ids_to_give = list(ENCHANT_IDS)
        else:
            ids_to_give = [_normalize_enchant_id(which)]

        book = ItemStack("minecraft:enchanted_book", count)
        meta = book.item_meta
        added = 0

        for ench_id in ids_to_give:
            try:
                if meta.add_enchant(ench_id, level, True):
                    added += 1
            except Exception:
                pass

        if added == 0:
            return 0

        book.set_item_meta(meta)

        # Add book to player inventory
        try:
            player.inventory.add_item(book)
        except Exception:
            # Fallback: set in main hand if add_item doesn't exist
            try:
                inv = player.inventory
                # Find first empty slot
                for slot in range(inv.size):
                    try:
                        slot_item = inv.get_item(slot)
                        if _is_empty_item(slot_item):
                            inv.set_item(slot, book)
                            break
                    except Exception:
                        continue
                else:
                    # No empty slot — drop via /give as last resort
                    safe_name = f'"{player.name}"'
                    self.server.dispatch_command(
                        self.server.command_sender,
                        f'give {safe_name} enchanted_book {count}'
                    )
            except Exception as e:
                player.send_message(f"§cFailed to give book: {e}")
                return 0

        return added

    # ----------------------- command handler --------------------------

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        if not isinstance(sender, Player):
            sender.send_message("§cThis command can only be used by players.")
            return True

        player: Player = sender

        if not _is_authorized(player):
            player.send_message(f"§cUnauthorized. You need the '{REQUIRED_TAG}' tag to use this.")
            return True

        cmd = command.name

        # ---- /op_enchant <enchant|all> <level> [player] ----
        if cmd == "op_enchant":
            if len(args) < 2:
                player.send_message("§eUsage: /op_enchant <enchant|all> <level> [player]")
                return True
            which = args[0]
            try:
                level = int(args[1])
            except ValueError:
                player.send_message("§cLevel must be a number.")
                return True
            target = self._find_target_player(player, args[2] if len(args) >= 3 else None)
            if not target:
                return True
            item = self._get_hand_item(target)
            count = self._apply_enchants_to_item(item, which, level)
            self._set_hand_item(target, item)
            if count == 0 and _is_empty_item(item):
                player.send_message("§eNo item in hand.")
            else:
                player.send_message(
                    f"§aApplied §f{count}§a enchant(s) to {target.name}'s held item @ §f{_clamp(level,1,MAX_LEVEL)}§a."
                )
                if target != player:
                    target.send_message(f"§bYour held item was enchanted by {player.name} ({count} enchants @ {level}).")
            return True

        # ---- /op_enchant_armor <enchant|all> <level> [player] ----
        if cmd == "op_enchant_armor":
            if len(args) < 2:
                player.send_message("§eUsage: /op_enchant_armor <enchant|all> <level> [player]")
                return True
            which = args[0]
            try:
                level = int(args[1])
            except ValueError:
                player.send_message("§cLevel must be a number.")
                return True
            target = self._find_target_player(player, args[2] if len(args) >= 3 else None)
            if not target:
                return True
            total = 0
            for slot_name, piece in self._armor_pieces(target):
                if not _is_empty_item(piece):
                    total += self._apply_enchants_to_item(piece, which, level)
                    self._set_armor_piece(target, slot_name, piece)
            if total == 0:
                player.send_message("§eNo armor found to enchant.")
            else:
                player.send_message(
                    f"§aApplied enchant(s) to {target.name}'s armor. Total: §f{total}§a @ {_clamp(level,1,MAX_LEVEL)}."
                )
                if target != player:
                    target.send_message(f"§bYour armor was enchanted by {player.name} (Total {total} @ {level}).")
            return True

        # ---- /strip_enchants [player] ----
        if cmd == "strip_enchants":
            target = self._find_target_player(player, args[0] if len(args) >= 1 else None)
            if not target:
                return True
            item = self._get_hand_item(target)
            removed = self._strip_enchants_from_item(item)
            self._set_hand_item(target, item)
            player.send_message(f"§aRemoved §f{removed}§a enchant(s) from {target.name}'s held item.")
            if target != player:
                target.send_message(f"§eYour held item's enchants were cleared by {player.name}.")
            return True

        # ---- /strip_enchants_armor [player] ----
        if cmd == "strip_enchants_armor":
            target = self._find_target_player(player, args[0] if len(args) >= 1 else None)
            if not target:
                return True
            total = 0
            for slot_name, piece in self._armor_pieces(target):
                if not _is_empty_item(piece):
                    total += self._strip_enchants_from_item(piece)
                    self._set_armor_piece(target, slot_name, piece)
            player.send_message(f"§aRemoved §f{total}§a enchant(s) from {target.name}'s armor.")
            if target != player:
                target.send_message(f"§eYour armor enchants were cleared by {player.name}.")
            return True

        # ---- /op_book <enchant|all> <level> [count] ----
        if cmd == "op_book":
            if len(args) < 2:
                player.send_message("§eUsage: /op_book <enchant|all> <level> [count]")
                return True
            which = args[0]
            try:
                level = int(args[1])
            except ValueError:
                player.send_message("§cLevel must be a number.")
                return True
            count = 1
            if len(args) >= 3:
                try:
                    count = max(1, min(64, int(args[2])))
                except ValueError:
                    count = 1
            added = self._give_enchanted_book(player, which, level, count)
            if added > 0:
                player.send_message(
                    f"§aGave §f{count}§a enchanted book(s) with §f{added}§a enchant(s) @ §f{_clamp(level,1,MAX_LEVEL)}§a. "
                    "§7(Use an §lAnvil§r§7 to apply.)"
                )
            else:
                player.send_message(f"§cUnknown enchantment '{which}'. Check the name and try again.")
            return True

        return False

    # ----------------------- lifecycle --------------------------------

    def on_enable(self) -> None:
        self.logger.info(f"Enabling {self.name} v{self.version}")
        self.logger.info(f"[{self.name}] Tag required: '{REQUIRED_TAG}'")
        self.logger.info(f"[{self.name}] Max level: {MAX_LEVEL}")
        self.logger.info(f"[{self.name}] Ready.")
