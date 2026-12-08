# LearnToPaintGood - publish_file hook extension: per-entity publish templates.
#
# Added 2026-12-08 (Adam/Vikki request). See DEVELOPMENT_NOTES.md
# "2026-12-08 - PitchDecks".
#
# Why: the Desktop app's own Publish button runs the *project-level*
# publisher settings (settings.tk-multi-publish2.standalone), so per-entity
# publish2 settings (Scripts, PitchDecks) never applied there and files were
# just registered in place. This hook lets one publisher config file a
# document into the right template based on the Link entity the artist picked
# in the Publisher (item.context.entity), the Task's Step, and the file's
# extension:
#
#   Entity Publish Templates:
#     CustomEntity11:
#       pdf: pitchdeck_publish            # extension -> template
#       ...
#       by_step:                          # optional per-Step override
#         ConceptArt: {jpg: pitchdeck_conceptart_publish, ...}
#
# A by_step entry replaces the extension map for that Step (Step.code). Anything
# not in the map (other entity types, other extensions) falls through to the
# stock behaviour untouched.
#
# For mapped files this hook resolves the publish path itself rather than via
# the stock no-work-template code, so that:
# - A template with a {name} key gets a short tag from the artist's source
#   filename ("Dragon Sketch_v02.jpg" -> "dragonSketch"), cleaned to letters
#   and digits. The stock code would drop the raw filename in, spaces and all.
#   If nothing usable is left (e.g. "___.png"), validation fails and asks the
#   artist to rename the file (Adam/Vikki, 2026-12-08) - no "untitled" guess,
#   which would make unrelated images versions of each other.
# - The publish name is stable per entity + Step (+ name tag), e.g.
#   "PitchDeck001_ConceptArt_dragonSketch.jpg", not the source filename. Stock
#   versioning only bumps when an existing publish has the same name AND path,
#   so differently named sources would otherwise all land on v001 and each
#   copy would overwrite the last.
# - It versions up past existing publishes and past files already on disk.
# - The path is fixed once at the start of publish(), so the disk check can't
#   see the freshly copied file and move on a version.
#
# Usage in config: hook: "{self}/publish_file.py:{config}/tk-multi-publish2/publish_file_entity_templates.py"

import os
import re

import sgtk
from sgtk import TankError

HookBaseClass = sgtk.get_hook_baseclass()

# Trailing version tokens stripped from a source filename before it becomes a
# name tag: "_v02", ".v003", " v1", "-V12". Plain numbers are kept on purpose
# ("IMG_4421" -> "img4421"), so camera files don't collapse into one tag.
_VERSION_TAIL = re.compile(r"[\s._-]*v\d+$", re.IGNORECASE)
_NAME_TAG_MAX = 32


class EntityTemplatePublishPlugin(HookBaseClass):
    @property
    def settings(self):
        base_settings = super(EntityTemplatePublishPlugin, self).settings or {}
        base_settings["Entity Publish Templates"] = {
            "type": "dict",
            "default": {},
            "description": (
                "Map of ShotGrid entity type -> {file extension: template name}, "
                "with an optional 'by_step' {Step code: {extension: template}} "
                "override. When the item's Link entity, Step and extension "
                "match, the file is copied to that publish template instead of "
                "being published in place."
            ),
        }
        return base_settings

    # ------------------------------------------------------------------ helpers

    def _extension(self, item):
        path = item.get_property("path")
        if not path:
            return None
        return os.path.splitext(path)[1].lstrip(".").lower() or None

    def _entity_name(self, entity):
        # Context entity dicts don't always carry "name"; fall back to code/id.
        name = entity.get("name") or entity.get("code")
        if not name:
            found = self.parent.sgtk.shotgun.find_one(
                entity["type"], [["id", "is", entity["id"]]], ["code"]
            )
            name = (found or {}).get("code") or str(entity["id"])
        return name

    def _name_tag(self, item):
        """Short letters-and-digits tag from the source filename (camelCase).

        Returns "" when the filename has nothing usable (e.g. "___.png",
        "v02.jpg"); validate() then fails the item rather than guessing.
        """
        base = os.path.splitext(os.path.basename(item.get_property("path") or ""))[0]
        base = _VERSION_TAIL.sub("", base)
        words = [w for w in re.split(r"[^A-Za-z0-9]+", base) if w]
        if not words:
            return ""
        first = words[0].lower() if words[0].isupper() else words[0][:1].lower() + words[0][1:]
        tag = first + "".join(
            w[:1].upper() + w[1:] for w in words[1:]
        )
        return tag[:_NAME_TAG_MAX]

    def _entity_template(self, settings, item):
        """Template from 'Entity Publish Templates' for this item, or None."""
        setting = settings.get("Entity Publish Templates")
        mapping = setting.value if setting else None
        entity = item.context.entity
        if not mapping or not entity:
            return None
        by_extension = mapping.get(entity["type"])
        if not by_extension:
            return None
        step = item.context.step
        by_step = by_extension.get("by_step") or {}
        if step and step.get("name") in by_step:
            by_extension = by_step[step["name"]]
        template_name = by_extension.get(self._extension(item))
        if not template_name:
            return None
        template = self.parent.engine.get_template_by_name(template_name)
        if template is None:
            raise Exception(
                "Entity Publish Templates names template '%s', which is not in "
                "templates.yml." % template_name
            )
        return template

    def _uses_entity_template(self, settings, item):
        # Only when the stock lookup found nothing (it wins if it did).
        if super(EntityTemplatePublishPlugin, self).get_publish_template(
            settings, item
        ):
            return False
        return self._entity_template(settings, item) is not None

    def _resolve_entity_publish_path(self, settings, item, template):
        ctx = item.context
        try:
            fields = ctx.as_template_fields(template, validate=True)
        except TankError:
            # No folders registered for this entity yet - create them (same
            # fallback as the stock plugin) and try again.
            ctx_entity = ctx.task or ctx.entity or ctx.project
            self.parent.sgtk.create_filesystem_structure(
                ctx_entity["type"], ctx_entity["id"]
            )
            fields = ctx.as_template_fields(template, validate=True)

        fields["version"] = 1
        fields["extension"] = self._extension(item)
        if "name" in template.keys:
            fields["name"] = self._name_tag(item)
            if not fields["name"]:
                raise Exception(self._no_name_message(item))

        missing = template.missing_keys(fields)
        if missing:
            raise Exception(
                "Could not fill %s for template %s from the Link/Task picked "
                "in the Publisher." % (", ".join(missing), template.name)
            )

        publish_name = self.get_publish_name(settings, item)
        publish_path = template.apply_fields(fields)
        while os.path.exists(
            publish_path
        ) or self.parent.util.get_conflicting_publishes(
            ctx, publish_path, publish_name
        ):
            fields["version"] += 1
            publish_path = template.apply_fields(fields)

        item.properties["publish_version_name"] = os.path.splitext(
            os.path.basename(publish_path)
        )[0]
        item.properties["publish_version"] = fields["version"]
        return publish_path

    def _needs_name_tag(self, settings, item):
        template = self._entity_template(settings, item)
        return template is not None and "name" in template.keys

    def _no_name_message(self, item):
        return (
            "'%s' has no usable name for the %s file name tag (it needs some "
            "letters or digits besides a version number). Rename the file, "
            "e.g. 'dragon sketch.jpg', and publish again."
            % (
                os.path.basename(item.get_property("path") or ""),
                (item.context.step or {}).get("name", "Step"),
            )
        )

    # ---------------------------------------------------------------- overrides

    def get_publish_template(self, settings, item):
        template = super(EntityTemplatePublishPlugin, self).get_publish_template(
            settings, item
        )
        if template:
            return template
        return self._entity_template(settings, item)

    def get_publish_name(self, settings, item):
        if item.get_property("publish_name") or not self._uses_entity_template(
            settings, item
        ):
            return super(EntityTemplatePublishPlugin, self).get_publish_name(
                settings, item
            )
        ctx = item.context
        parts = [self._entity_name(ctx.entity)]
        if ctx.step:
            parts.append(ctx.step["name"])
        if "name" in self._entity_template(settings, item).keys:
            parts.append(self._name_tag(item))
        return "%s.%s" % ("_".join(parts), self._extension(item))

    def get_publish_path(self, settings, item):
        if item.get_property("publish_path") or not self._uses_entity_template(
            settings, item
        ):
            return super(EntityTemplatePublishPlugin, self).get_publish_path(
                settings, item
            )
        return self._resolve_entity_publish_path(
            settings, item, self._entity_template(settings, item)
        )

    def publish(self, settings, item):
        # Resolve the target once, before anything is copied, so every later
        # lookup in the stock publish() (copy, register) uses the same path.
        if self._uses_entity_template(settings, item):
            if not item.get_property("publish_name"):
                item.properties["publish_name"] = self.get_publish_name(
                    settings, item
                )
            if not item.get_property("publish_path"):
                item.properties["publish_path"] = self.get_publish_path(
                    settings, item
                )
        return super(EntityTemplatePublishPlugin, self).publish(settings, item)

    def validate(self, settings, item):
        if self._uses_entity_template(settings, item) and not item.context.step:
            msg = (
                "%s '%s' needs a Task: pick one of its Tasks (e.g. Outline, "
                "Draft) as the Link in the Publisher so the file can be named "
                "and filed by Step."
                % (item.context.entity["type"], self._entity_name(item.context.entity))
            )
            self.logger.error(msg)
            raise Exception(msg)
        if (
            self._uses_entity_template(settings, item)
            and self._needs_name_tag(settings, item)
            and not self._name_tag(item)
        ):
            msg = self._no_name_message(item)
            self.logger.error(msg)
            raise Exception(msg)
        return super(EntityTemplatePublishPlugin, self).validate(settings, item)
