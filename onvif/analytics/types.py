# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF analytics types, translated from analytics/types.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif


@struct
class GetSupportedRules:
    __xml_name__ = "tan:GetSupportedRules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")


@struct
class CreateRules:
    __xml_name__ = "tan:CreateRules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")
    Rule: onvif.Config = xf("tan:Rule", factory=lambda: onvif.Config())


@struct
class DeleteRules:
    __xml_name__ = "tan:DeleteRules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")
    RuleName: xsd.String = xf("tan:RuleName")


@struct
class GetRules:
    __xml_name__ = "tan:GetRules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")


@struct
class GetRuleOptions:
    __xml_name__ = "tan:GetRuleOptions"
    RuleType: xsd.QName = xf("tan:RuleType")
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")


@struct
class ModifyRules:
    __xml_name__ = "tan:ModifyRules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")
    Rule: onvif.Config = xf("tan:Rule", factory=lambda: onvif.Config())


@struct
class GetServiceCapabilities:
    __xml_name__ = "tan:GetServiceCapabilities"


@struct
class GetSupportedAnalyticsModules:
    __xml_name__ = "tan:GetSupportedAnalyticsModules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")


@struct
class GetAnalyticsModuleOptions:
    __xml_name__ = "tan:GetAnalyticsModuleOptions"
    Type: xsd.QName = xf("tan:Type")
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")


@struct
class CreateAnalyticsModules:
    __xml_name__ = "tan:CreateAnalyticsModules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")
    AnalyticsModule: onvif.Config = xf("tan:AnalyticsModule", factory=lambda: onvif.Config())


@struct
class DeleteAnalyticsModules:
    __xml_name__ = "tan:DeleteAnalyticsModules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")
    AnalyticsModuleName: xsd.String = xf("tan:AnalyticsModuleName")


@struct
class GetAnalyticsModules:
    __xml_name__ = "tan:GetAnalyticsModules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")


@struct
class ModifyAnalyticsModules:
    __xml_name__ = "tan:ModifyAnalyticsModules"
    ConfigurationToken: onvif.ReferenceToken = xf("tan:ConfigurationToken")
    AnalyticsModule: onvif.Config = xf("tan:AnalyticsModule", factory=lambda: onvif.Config())
