# Copyright (c) 2018 Shotgun Software Inc.
#
# CONFIDENTIAL AND PROPRIETARY
#
# This work is provided "AS IS" and subject to the Shotgun Pipeline Toolkit
# Source Code License included in this distribution package. See LICENSE.
# By accessing, using, copying or modifying this work you indicate your
# agreement to the Shotgun Pipeline Toolkit Source Code License. All rights
# not expressly granted therein are reserved by Shotgun Software Inc.

"""
Hook which chooses an environment file to use based on the current context.
"""

from tank import Hook


class PickEnvironment(Hook):
    def execute(self, context, **kwargs):
        """
        The default implementation assumes there are three environments, called shot, asset
        and project, and switches to these based on entity type.
        """
        if context.source_entity:
            if context.source_entity["type"] == "Version":
                return "version"
            elif context.source_entity["type"] == "PublishedFile":
                return "publishedfile"
            elif context.source_entity["type"] == "Playlist":
                return "playlist"

        if context.project is None:
            # Our context is completely empty. We're going into the site context.
            return "site"

        if context.entity is None:
            # We have a project but not an entity.
            return "project"

        if context.entity and context.step is None:
            # We have an entity but no step.
            if context.entity["type"] == "Shot":
                return "shot"
            if context.entity["type"] == "Asset":
                return "asset"
            if context.entity["type"] == "Sequence":
                return "sequence"
            if context.entity["type"] == "Episode":
                return "episode"
            if context.entity["type"] == "CustomEntity01":
                # Score
                return "score"
            if context.entity["type"] == "CustomEntity04":
                # Song
                return "song"
            if context.entity["type"] == "CustomEntity02":
                # SoundFX
                return "soundfx"
            if context.entity["type"] == "CustomEntity09":
                # Scripts
                return "script"
            if context.entity["type"] == "CustomEntity11":
                # PitchDecks
                return "pitchdeck"

        if context.entity and context.step:
            # We have a step and an entity.
            if context.entity["type"] == "Shot":
                return "shot_step"
            if context.entity["type"] == "Asset":
                return "asset_step"
            if context.entity["type"] == "CustomEntity01":
                # Score - no Step-driven folders, but older Score records
                # from before the Score/Song split may still carry a task/
                # step context, so route those somewhere valid too rather
                # than falling through to None.
                return "score_step"
            if context.entity["type"] == "CustomEntity04":
                # Song
                return "song_step"
            if context.entity["type"] == "CustomEntity02":
                # SoundFX
                return "soundfx_step"
            if context.entity["type"] == "CustomEntity09":
                # Scripts
                return "script_step"
            if context.entity["type"] == "CustomEntity11":
                # PitchDecks
                return "pitchdeck_step"

        return None
