#Boa:Frame:VPCheckerBoaFrame
# -*- coding: utf-8 -*-
"""Boa-managed checker frame. Business logic stays outside generated methods."""

import os
from pathlib import Path
import subprocess
import sys

import wx

from tools.checker_options import CheckerRunOptions, defaults, load_profile, save_profile, unique_path, comparison_directory, unique_comparison_report
from VP_Checker_Controller import CheckerRunner, open_path, prepare_run


def create(parent):
    return VPCheckerBoaFrame(parent)


[wxID_VPCHECKERBOAFRAME, wxID_VPCHECKERBOAFRAMEARCHIVELABEL, 
 wxID_VPCHECKERBOAFRAMEARCHIVETEXT, wxID_VPCHECKERBOAFRAMEAXISCHOICE, 
 wxID_VPCHECKERBOAFRAMEAXISLABEL, wxID_VPCHECKERBOAFRAMEBROWSEARCHIVEBUTTON, 
 wxID_VPCHECKERBOAFRAMEBROWSECONFIGBUTTON, 
 wxID_VPCHECKERBOAFRAMEBROWSECONSTRAINTSBUTTON, 
 wxID_VPCHECKERBOAFRAMEBROWSEDNABUTTON, 
 wxID_VPCHECKERBOAFRAMEBROWSEFOLDERBUTTON, 
 wxID_VPCHECKERBOAFRAMEBROWSEINPUTBUTTON, 
 wxID_VPCHECKERBOAFRAMEBROWSEMAPBUTTON, wxID_VPCHECKERBOAFRAMEBROWSERAWBUTTON, 
 wxID_VPCHECKERBOAFRAMECHECKERBOOK, wxID_VPCHECKERBOAFRAMECLUSTERLABEL, 
 wxID_VPCHECKERBOAFRAMECLUSTERTEXT, wxID_VPCHECKERBOAFRAMECOMPARISONCHECK, 
 wxID_VPCHECKERBOAFRAMECONFIGLABEL, wxID_VPCHECKERBOAFRAMECONFIGTEXT, 
 wxID_VPCHECKERBOAFRAMECONSTRAINTSLABEL, 
 wxID_VPCHECKERBOAFRAMECONSTRAINTSTEXT, wxID_VPCHECKERBOAFRAMECOPYBUTTON, 
 wxID_VPCHECKERBOAFRAMECOUSINCMLABEL, wxID_VPCHECKERBOAFRAMECOUSINCMTEXT, 
 wxID_VPCHECKERBOAFRAMECOUSINSNPSLABEL, wxID_VPCHECKERBOAFRAMECOUSINSNPSTEXT, 
 wxID_VPCHECKERBOAFRAMEDIGITWIDTHLABEL, wxID_VPCHECKERBOAFRAMEDIGITWIDTHTEXT, 
 wxID_VPCHECKERBOAFRAMEDNALABEL, wxID_VPCHECKERBOAFRAMEDNATEXT, 
 wxID_VPCHECKERBOAFRAMEEVIDENCECHOICE, wxID_VPCHECKERBOAFRAMEEVIDENCELABEL, 
 wxID_VPCHECKERBOAFRAMEEVIDENCEPANEL, wxID_VPCHECKERBOAFRAMEFILESPANEL, 
 wxID_VPCHECKERBOAFRAMEFIRSTCOLUMNLABEL, 
 wxID_VPCHECKERBOAFRAMEFIRSTCOLUMNTEXT, wxID_VPCHECKERBOAFRAMEFIRSTROWLABEL, 
 wxID_VPCHECKERBOAFRAMEFIRSTROWTEXT, wxID_VPCHECKERBOAFRAMEFOLDERLABEL, 
 wxID_VPCHECKERBOAFRAMEFOLDERTEXT, wxID_VPCHECKERBOAFRAMEFORMATCHOICE, 
 wxID_VPCHECKERBOAFRAMEFORMATLABEL, wxID_VPCHECKERBOAFRAMEGROUPLABEL, 
 wxID_VPCHECKERBOAFRAMEGROUPTEXT, wxID_VPCHECKERBOAFRAMEHYPOTHESESCHECK, 
 wxID_VPCHECKERBOAFRAMEIMAGESCHECK, wxID_VPCHECKERBOAFRAMEINFERENCEPANEL, 
 wxID_VPCHECKERBOAFRAMEINFERENCETEXT, wxID_VPCHECKERBOAFRAMEINPUTLABEL, 
 wxID_VPCHECKERBOAFRAMEINPUTTEXT, wxID_VPCHECKERBOAFRAMEJOINLABEL, 
 wxID_VPCHECKERBOAFRAMEJOINTEXT, wxID_VPCHECKERBOAFRAMELAYOUTPANEL, 
 wxID_VPCHECKERBOAFRAMEMAPINPUTLABEL, wxID_VPCHECKERBOAFRAMEMAPINPUTTEXT, 
 wxID_VPCHECKERBOAFRAMEMAPOUTPUTLABEL, wxID_VPCHECKERBOAFRAMEMAPOUTPUTTEXT, 
 wxID_VPCHECKERBOAFRAMEMINIMUMCLUSTERLABEL, 
 wxID_VPCHECKERBOAFRAMEMINIMUMCLUSTERTEXT, 
 wxID_VPCHECKERBOAFRAMENAMECOLUMNLABEL, wxID_VPCHECKERBOAFRAMENAMECOLUMNTEXT, 
 wxID_VPCHECKERBOAFRAMEOPENFOLDERBUTTON, 
 wxID_VPCHECKERBOAFRAMEOPENREPORTBUTTON, 
 wxID_VPCHECKERBOAFRAMEOPENWORKBOOKBUTTON, 
 wxID_VPCHECKERBOAFRAMEOPERATIONCHOICE, wxID_VPCHECKERBOAFRAMEOPERATIONLABEL, 
 wxID_VPCHECKERBOAFRAMEOPERATIONPANEL, wxID_VPCHECKERBOAFRAMEOUTPUTTEXT, 
 wxID_VPCHECKERBOAFRAMEPADLABEL, wxID_VPCHECKERBOAFRAMEPADTEXT, 
 wxID_VPCHECKERBOAFRAMEPATHSTEXT, wxID_VPCHECKERBOAFRAMERAWLABEL, 
 wxID_VPCHECKERBOAFRAMERAWTEXT, wxID_VPCHECKERBOAFRAMEREPORTLABEL, 
 wxID_VPCHECKERBOAFRAMEREPORTTEXT, wxID_VPCHECKERBOAFRAMERESTOREBUTTON, 
 wxID_VPCHECKERBOAFRAMERPROWLABEL, wxID_VPCHECKERBOAFRAMERPROWTEXT, 
 wxID_VPCHECKERBOAFRAMERUNBUTTON, wxID_VPCHECKERBOAFRAMESAFETYTEXT, 
 wxID_VPCHECKERBOAFRAMESIBLINGSLABEL, wxID_VPCHECKERBOAFRAMESIBLINGSTEXT, 
 wxID_VPCHECKERBOAFRAMESTATUSBAR, wxID_VPCHECKERBOAFRAMESTOPBUTTON, 
 wxID_VPCHECKERBOAFRAMESTRICTCHECK, wxID_VPCHECKERBOAFRAMESTRIDELABEL, 
 wxID_VPCHECKERBOAFRAMESTRIDETEXT, wxID_VPCHECKERBOAFRAMETABLESCHECK, 
 wxID_VPCHECKERBOAFRAMETRANSITIONCHOICE, 
 wxID_VPCHECKERBOAFRAMETRANSITIONLABEL, wxID_VPCHECKERBOAFRAMEWORKBOOKLABEL, 
 wxID_VPCHECKERBOAFRAMEWORKBOOKTEXT, 
] = [wx.NewIdRef() for _init_ctrls in range(92)]


[wxID_VPCHECKERBOAFRAMEEXITITEM, wxID_VPCHECKERBOAFRAMELOADITEM, 
 wxID_VPCHECKERBOAFRAMEOPENITEM, wxID_VPCHECKERBOAFRAMESAVEITEM, 
] = [wx.NewIdRef() for _init_coll_fileMenu_Items in range(4)]


[wxID_VPCHECKERBOAFRAMERUNITEM, wxID_VPCHECKERBOAFRAMESTOPITEM, 
] = [wx.NewIdRef() for _init_coll_runMenu_Items in range(2)]


[wxID_VPCHECKERBOAFRAMEABOUTITEM, wxID_VPCHECKERBOAFRAMEDOCSITEM, 
] = [wx.NewIdRef() for _init_coll_helpMenu_Items in range(2)]


class VPCheckerBoaFrame(wx.Frame):
    def _init_coll_archiveRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.archiveLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.archiveText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseArchiveButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_transitionRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.transitionLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.transitionChoice, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_cousinSnpsRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.cousinSnpsLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.cousinSnpsText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_cousinCmRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.cousinCmLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.cousinCmText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_minimumClusterRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.minimumClusterLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.minimumClusterText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_clusterRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.clusterLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.clusterText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_constraintsRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.constraintsLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.constraintsText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseConstraintsButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_rawRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.rawLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.rawText, 1, border=3, flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseRawButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_dnaRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.dnaLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.dnaText, 1, border=3, flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseDnaButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_evidenceRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.evidenceLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.evidenceChoice, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_mapOutputRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.mapOutputLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.mapOutputText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_mapInputRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.mapInputLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.mapInputText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseMapButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_padRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.padLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.padText, 1, border=3, flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_joinRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.joinLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.joinText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_groupRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.groupLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.groupText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_axisRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.axisLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.axisChoice, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_digitWidthRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.digitWidthLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.digitWidthText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_strideRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.strideLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.strideText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_siblingsRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.siblingsLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.siblingsText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_firstRowRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.firstRowLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.firstRowText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_rpRowRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.rpRowLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.rpRowText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_firstColumnRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.firstColumnLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.firstColumnText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_nameColumnRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.nameColumnLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.nameColumnText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_strictRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.strictCheck, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_hypothesesRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.hypothesesCheck, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_imagesRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.imagesCheck, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_tablesRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.tablesCheck, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_operationRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.operationLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.operationChoice, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_configRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.configLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.configText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseConfigButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_formatRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.formatLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.formatChoice, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_reportRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.reportLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.reportText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_workbookRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.workbookLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.workbookText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_folderRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.folderLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.folderText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseFolderButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_inputRowSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.inputLabel, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.inputText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.browseInputButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_inferenceSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.transitionRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.archiveRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.inferenceText, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.restoreButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_evidenceSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.evidenceRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.dnaRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.rawRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.constraintsRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.clusterRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.minimumClusterRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.cousinCmRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.cousinSnpsRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_layoutSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.nameColumnRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.firstColumnRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.rpRowRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.firstRowRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.siblingsRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.strideRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.digitWidthRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.axisRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.groupRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.joinRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.padRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.mapInputRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.mapOutputRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_operationSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.operationRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.tablesRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.imagesRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.hypothesesRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.strictRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.comparisonCheck, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_filesSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.inputRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.folderRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.workbookRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.reportRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.formatRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.configRowSizer, 0, border=0,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_actionsSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.runButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.stopButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.openReportButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.openWorkbookButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.openFolderButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.copyButton, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_mainSizer_Items(self, parent):
        # generated method, don't edit

        parent.Add(self.checkerBook, 4, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.safetyText, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.pathsText, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.actionsSizer, 0, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))
        parent.Add(self.outputText, 1, border=3,
              flag=int(wx.ALL) | int(wx.EXPAND))

    def _init_coll_helpMenu_Items(self, parent):
        # generated method, don't edit

        parent.Append(helpString='Checker documentation',
              id=wxID_VPCHECKERBOAFRAMEDOCSITEM, item='&Checker documentation')
        parent.Append(helpString='About', id=wxID_VPCHECKERBOAFRAMEABOUTITEM,
              item='&About')

    def _init_coll_runMenu_Items(self, parent):
        # generated method, don't edit

        parent.Append(helpString='Run', id=wxID_VPCHECKERBOAFRAMERUNITEM,
              item='&Run')
        parent.Append(helpString='Stop', id=wxID_VPCHECKERBOAFRAMESTOPITEM,
              item='&Stop')

    def _init_coll_fileMenu_Items(self, parent):
        # generated method, don't edit

        parent.Append(helpString='Open workbook',
              id=wxID_VPCHECKERBOAFRAMEOPENITEM, item='&Open workbook')
        parent.Append(helpString='Load checker profile',
              id=wxID_VPCHECKERBOAFRAMELOADITEM, item='&Load checker profile')
        parent.Append(helpString='Save checker profile',
              id=wxID_VPCHECKERBOAFRAMESAVEITEM, item='&Save checker profile')
        parent.Append(helpString='Exit', id=wxID_VPCHECKERBOAFRAMEEXITITEM,
              item='E&xit')

    def _init_coll_menuBar_Menus(self, parent):
        # generated method, don't edit

        parent.Append(menu=self.fileMenu, title='&File')
        parent.Append(menu=self.runMenu, title='&Run')
        parent.Append(menu=self.helpMenu, title='&Help')

    def _init_coll_checkerBook_Pages(self, parent):
        # generated method, don't edit

        parent.AddPage(imageId=-1, page=self.filesPanel, select=True,
              text='Files and output')
        parent.AddPage(imageId=-1, page=self.operationPanel, select=False,
              text='Operation')
        parent.AddPage(imageId=-1, page=self.layoutPanel, select=False,
              text='Layout and RP coordinates')
        parent.AddPage(imageId=-1, page=self.evidencePanel, select=False,
              text='SNP and relative evidence')
        parent.AddPage(imageId=-1, page=self.inferencePanel, select=False,
              text='Inference and report')

    def _init_coll_statusBar_Fields(self, parent):
        # generated method, don't edit
        parent.SetFieldsCount(3)

        parent.SetFieldsCount(1)
        parent.SetStatusText(i=0, text='Idle')
        parent.SetStatusWidths([-1])

        parent.SetStatusWidths([-1])

    def _init_utils(self):
        # generated method, don't edit
        self.menuBar = wx.MenuBar()

        self.fileMenu = wx.Menu(title='')

        self.runMenu = wx.Menu(title='')

        self.helpMenu = wx.Menu(title='')

        self._init_coll_menuBar_Menus(self.menuBar)
        self._init_coll_fileMenu_Items(self.fileMenu)
        self._init_coll_runMenu_Items(self.runMenu)
        self._init_coll_helpMenu_Items(self.helpMenu)

    def _init_sizers(self):
        # generated method, don't edit
        self.mainSizer = wx.BoxSizer(orient=wx.VERTICAL)

        self.actionsSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.filesSizer = wx.BoxSizer(orient=wx.VERTICAL)

        self.operationSizer = wx.BoxSizer(orient=wx.VERTICAL)

        self.layoutSizer = wx.BoxSizer(orient=wx.VERTICAL)

        self.evidenceSizer = wx.BoxSizer(orient=wx.VERTICAL)

        self.inferenceSizer = wx.BoxSizer(orient=wx.VERTICAL)

        self.inputRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.folderRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.workbookRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.reportRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.formatRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.configRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.operationRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.tablesRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.imagesRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.hypothesesRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.strictRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.nameColumnRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.firstColumnRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.rpRowRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.firstRowRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.siblingsRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.strideRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.digitWidthRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.axisRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.groupRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.joinRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.padRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.mapInputRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.mapOutputRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.evidenceRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.dnaRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.rawRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.constraintsRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.clusterRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.minimumClusterRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.cousinCmRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.cousinSnpsRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.transitionRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self.archiveRowSizer = wx.BoxSizer(orient=wx.HORIZONTAL)

        self._init_coll_mainSizer_Items(self.mainSizer)
        self._init_coll_actionsSizer_Items(self.actionsSizer)
        self._init_coll_filesSizer_Items(self.filesSizer)
        self._init_coll_operationSizer_Items(self.operationSizer)
        self._init_coll_layoutSizer_Items(self.layoutSizer)
        self._init_coll_evidenceSizer_Items(self.evidenceSizer)
        self._init_coll_inferenceSizer_Items(self.inferenceSizer)
        self._init_coll_inputRowSizer_Items(self.inputRowSizer)
        self._init_coll_folderRowSizer_Items(self.folderRowSizer)
        self._init_coll_workbookRowSizer_Items(self.workbookRowSizer)
        self._init_coll_reportRowSizer_Items(self.reportRowSizer)
        self._init_coll_formatRowSizer_Items(self.formatRowSizer)
        self._init_coll_configRowSizer_Items(self.configRowSizer)
        self._init_coll_operationRowSizer_Items(self.operationRowSizer)
        self._init_coll_tablesRowSizer_Items(self.tablesRowSizer)
        self._init_coll_imagesRowSizer_Items(self.imagesRowSizer)
        self._init_coll_hypothesesRowSizer_Items(self.hypothesesRowSizer)
        self._init_coll_strictRowSizer_Items(self.strictRowSizer)
        self._init_coll_nameColumnRowSizer_Items(self.nameColumnRowSizer)
        self._init_coll_firstColumnRowSizer_Items(self.firstColumnRowSizer)
        self._init_coll_rpRowRowSizer_Items(self.rpRowRowSizer)
        self._init_coll_firstRowRowSizer_Items(self.firstRowRowSizer)
        self._init_coll_siblingsRowSizer_Items(self.siblingsRowSizer)
        self._init_coll_strideRowSizer_Items(self.strideRowSizer)
        self._init_coll_digitWidthRowSizer_Items(self.digitWidthRowSizer)
        self._init_coll_axisRowSizer_Items(self.axisRowSizer)
        self._init_coll_groupRowSizer_Items(self.groupRowSizer)
        self._init_coll_joinRowSizer_Items(self.joinRowSizer)
        self._init_coll_padRowSizer_Items(self.padRowSizer)
        self._init_coll_mapInputRowSizer_Items(self.mapInputRowSizer)
        self._init_coll_mapOutputRowSizer_Items(self.mapOutputRowSizer)
        self._init_coll_evidenceRowSizer_Items(self.evidenceRowSizer)
        self._init_coll_dnaRowSizer_Items(self.dnaRowSizer)
        self._init_coll_rawRowSizer_Items(self.rawRowSizer)
        self._init_coll_constraintsRowSizer_Items(self.constraintsRowSizer)
        self._init_coll_clusterRowSizer_Items(self.clusterRowSizer)
        self._init_coll_minimumClusterRowSizer_Items(self.minimumClusterRowSizer)
        self._init_coll_cousinCmRowSizer_Items(self.cousinCmRowSizer)
        self._init_coll_cousinSnpsRowSizer_Items(self.cousinSnpsRowSizer)
        self._init_coll_transitionRowSizer_Items(self.transitionRowSizer)
        self._init_coll_archiveRowSizer_Items(self.archiveRowSizer)

        self.filesPanel.SetSizer(self.filesSizer)
        self.operationPanel.SetSizer(self.operationSizer)
        self.layoutPanel.SetSizer(self.layoutSizer)
        self.evidencePanel.SetSizer(self.evidenceSizer)
        self.inferencePanel.SetSizer(self.inferenceSizer)
        self.SetSizer(self.mainSizer)

    def _init_ctrls(self, prnt):
        # generated method, don't edit
        wx.Frame.__init__(self, id=wxID_VPCHECKERBOAFRAME,
              name='VPCheckerBoaFrame', parent=prnt, pos=wx.Point(80, 40),
              size=wx.Size(1060, 800), style=wx.DEFAULT_FRAME_STYLE,
              title='Visual Phaser Workbook Checker')
        self._init_utils()
        self.SetClientSize(wx.Size(1044, 761))
        self.SetMenuBar(self.menuBar)
        self.Bind(wx.EVT_MENU, self.OnBrowseInput,
              id=wxID_VPCHECKERBOAFRAMEOPENITEM)
        self.Bind(wx.EVT_MENU, self.OnLoadProfile,
              id=wxID_VPCHECKERBOAFRAMELOADITEM)
        self.Bind(wx.EVT_MENU, self.OnSaveProfile,
              id=wxID_VPCHECKERBOAFRAMESAVEITEM)
        self.Bind(wx.EVT_MENU, self.OnExit, id=wxID_VPCHECKERBOAFRAMEEXITITEM)
        self.Bind(wx.EVT_MENU, self.OnRun, id=wxID_VPCHECKERBOAFRAMERUNITEM)
        self.Bind(wx.EVT_MENU, self.OnStop, id=wxID_VPCHECKERBOAFRAMESTOPITEM)
        self.Bind(wx.EVT_MENU, self.OnDocumentation,
              id=wxID_VPCHECKERBOAFRAMEDOCSITEM)
        self.Bind(wx.EVT_MENU, self.OnAbout, id=wxID_VPCHECKERBOAFRAMEABOUTITEM)
        self.Bind(wx.EVT_CLOSE, self.OnClose)

        self.statusBar = wx.StatusBar(id=wxID_VPCHECKERBOAFRAMESTATUSBAR,
              name='statusBar', parent=self, style=0)
        self._init_coll_statusBar_Fields(self.statusBar)
        self.SetStatusBar(self.statusBar)

        self.checkerBook = wx.Notebook(id=wxID_VPCHECKERBOAFRAMECHECKERBOOK,
              name='checkerBook', parent=self, pos=wx.Point(3, 3),
              size=wx.Size(1038, 450), style=0)

        self.filesPanel = wx.Panel(id=wxID_VPCHECKERBOAFRAMEFILESPANEL,
              name='filesPanel', parent=self.checkerBook, pos=wx.Point(0, 0),
              size=wx.Size(1030, 422), style=wx.TAB_TRAVERSAL)

        self.inputLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEINPUTLABEL,
              label='Input workbook (.xlsx)', name='inputLabel',
              parent=self.filesPanel, pos=wx.Point(3, 3), size=wx.Size(390, 25),
              style=0)

        self.inputText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEINPUTTEXT,
              name='inputText', parent=self.filesPanel, pos=wx.Point(399, 3),
              size=wx.Size(532, 25), style=0, value='')
        self.inputText.SetToolTip('Select the Visual Phaser XLSX workbook to check.\nThe source workbook is never modified.\nUse the operation selector to choose a refined copy or a report only.')

        self.browseInputButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSEINPUTBUTTON,
              label='Browse...', name='browseInputButton',
              parent=self.filesPanel, pos=wx.Point(937, 3), size=wx.Size(90,
              25), style=0)
        self.browseInputButton.SetToolTip('Browse for the input XLSX workbook.\nChoose an existing Visual Phaser workbook.\nThe checker leaves this file unchanged.')
        self.browseInputButton.Bind(wx.EVT_BUTTON, self.OnBrowseInput)

        self.folderLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEFOLDERLABEL,
              label='Output folder (blank: input folder)', name='folderLabel',
              parent=self.filesPanel, pos=wx.Point(3, 34), size=wx.Size(390,
              25), style=0)

        self.folderText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEFOLDERTEXT,
              name='folderText', parent=self.filesPanel, pos=wx.Point(399, 34),
              size=wx.Size(532, 25), style=0, value='')
        self.folderText.SetToolTip('Folder for reports and new workbooks.\nLeave blank to use the input workbook folder.\nAbsolute output filenames override this folder.')

        self.browseFolderButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSEFOLDERBUTTON,
              label='Browse...', name='browseFolderButton',
              parent=self.filesPanel, pos=wx.Point(937, 34), size=wx.Size(90,
              25), style=0)
        self.browseFolderButton.SetToolTip('Choose the folder for checker outputs.\nReports and new workbook filenames are placed here.\nLeave the folder field blank to use the input folder.')
        self.browseFolderButton.Bind(wx.EVT_BUTTON, self.OnBrowseFolder)

        self.workbookLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEWORKBOOKLABEL,
              label='New workbook filename (blank: automatic)',
              name='workbookLabel', parent=self.filesPanel, pos=wx.Point(3, 65),
              size=wx.Size(390, 25), style=0)

        self.workbookText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEWORKBOOKTEXT,
              name='workbookText', parent=self.filesPanel, pos=wx.Point(399,
              65), size=wx.Size(628, 25), style=0, value='')
        self.workbookText.SetToolTip('Name of the new refined XLSX workbook.\nLeave blank for an automatically named copy; an absolute path overrides the folder.\nOnly supported blank assignments are filled; report-only modes create no workbook.')

        self.reportLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEREPORTLABEL,
              label='Report filename', name='reportLabel',
              parent=self.filesPanel, pos=wx.Point(3, 96), size=wx.Size(390,
              25), style=0)

        self.reportText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEREPORTTEXT,
              name='reportText', parent=self.filesPanel, pos=wx.Point(399, 96),
              size=wx.Size(628, 25), style=0, value='check_result.md')
        self.reportText.SetToolTip('Filename for the prioritized checker report.\nA relative filename uses the output folder; an absolute path overrides it.\nExisting reports are preserved by adding a numeric suffix.')

        self.formatLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEFORMATLABEL,
              label='Report format', name='formatLabel', parent=self.filesPanel,
              pos=wx.Point(3, 127), size=wx.Size(390, 25), style=0)

        self.formatChoice = wx.Choice(choices=['markdown', 'text'],
              id=wxID_VPCHECKERBOAFRAMEFORMATCHOICE, name='formatChoice',
              parent=self.filesPanel, pos=wx.Point(399, 127), size=wx.Size(628,
              23), style=0)
        self.formatChoice.SetToolTip('Choose Markdown tables or a plain text report.\nBoth formats contain the prioritized checker findings.\nChoose a matching filename extension for convenient viewing.')
        self.formatChoice.SetSelection(0)

        self.configLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMECONFIGLABEL,
              label='Optional trusted VP config (.py)', name='configLabel',
              parent=self.filesPanel, pos=wx.Point(3, 158), size=wx.Size(390,
              25), style=0)

        self.configText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMECONFIGTEXT,
              name='configText', parent=self.filesPanel, pos=wx.Point(399, 158),
              size=wx.Size(532, 25), style=0, value='')
        self.configText.SetToolTip('Optional trusted local Visual Phaser Python configuration.\nIt executes in the checker subprocess only when Run is pressed.\nProfile loading and preview do not execute it; Workbook only does not load DNA.')

        self.browseConfigButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSECONFIGBUTTON,
              label='Browse...', name='browseConfigButton',
              parent=self.filesPanel, pos=wx.Point(937, 158), size=wx.Size(90,
              25), style=0)
        self.browseConfigButton.SetToolTip('Browse for a trusted Visual Phaser Python configuration.\nThis can supply family relationships and scanner settings.\nPython configuration code executes when the checker runs.')
        self.browseConfigButton.Bind(wx.EVT_BUTTON, self.OnBrowseConfig)

        self.operationPanel = wx.Panel(id=wxID_VPCHECKERBOAFRAMEOPERATIONPANEL,
              name='operationPanel', parent=self.checkerBook, pos=wx.Point(0,
              0), size=wx.Size(1030, 422), style=wx.TAB_TRAVERSAL)

        self.operationLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEOPERATIONLABEL,
              label='Operation', name='operationLabel',
              parent=self.operationPanel, pos=wx.Point(3, 3), size=wx.Size(390,
              25), style=0)

        self.operationChoice = wx.Choice(choices=['Check and refine a copy',
              'Check only / report only',
              'Newly generated unassigned workbook'],
              id=wxID_VPCHECKERBOAFRAMEOPERATIONCHOICE, name='operationChoice',
              parent=self.operationPanel, pos=wx.Point(399, 3),
              size=wx.Size(628, 23), style=0)
        self.operationChoice.SetToolTip('Choose a refined copy, report only, or a newly generated unassigned workbook.\nRefinement fills only supported blanks in a new copy.\nUnassigned mode avoids assumptions about existing grandparent assignments.')
        self.operationChoice.SetSelection(0)

        self.tablesCheck = wx.CheckBox(id=wxID_VPCHECKERBOAFRAMETABLESCHECK,
              label='Compare numeric match/FIR tables', name='tablesCheck',
              parent=self.operationPanel, pos=wx.Point(3, 34),
              size=wx.Size(1024, 25), style=0)
        self.tablesCheck.SetToolTip('Compare saved numeric MATCH/FIR tables with phase assignments.\nEnabled by default; inconsistencies appear in the report.\nTurning this off still allows tables to support coordinate mapping.')
        self.tablesCheck.SetValue(True)

        self.imagesCheck = wx.CheckBox(id=wxID_VPCHECKERBOAFRAMEIMAGESCHECK,
              label='Compare embedded pairwise graphics', name='imagesCheck',
              parent=self.operationPanel, pos=wx.Point(3, 65),
              size=wx.Size(1024, 25), style=0)
        self.imagesCheck.SetToolTip('Include advisory checks of embedded chromosome plots.\nEnabled by default; unreadable or misaligned images may be skipped.\nPlots derived from the same data are not independent evidence.')
        self.imagesCheck.SetValue(True)

        self.hypothesesCheck = wx.CheckBox(id=wxID_VPCHECKERBOAFRAMEHYPOTHESESCHECK,
              label='Evaluate review-only correction hypotheses',
              name='hypothesesCheck', parent=self.operationPanel,
              pos=wx.Point(3, 96), size=wx.Size(1024, 25), style=0)
        self.hypothesesCheck.SetToolTip('Search for local correction alternatives for manual review.\nEnabled by default; suggested corrections do not overwrite assignments.\nTurning this off still permits conservative blank-fill planning.')
        self.hypothesesCheck.SetValue(True)

        self.strictCheck = wx.CheckBox(id=wxID_VPCHECKERBOAFRAMESTRICTCHECK,
              label='Strict exit status (warnings count as findings)',
              name='strictCheck', parent=self.operationPanel, pos=wx.Point(3,
              127), size=wx.Size(1024, 25), style=0)
        self.strictCheck.SetToolTip('Use strict exit status: warnings also produce exit code 1.\nNormally disabled; findings can produce code 1 without a processing failure.\nThis changes the exit status policy, not the evidence thresholds.')
        self.strictCheck.SetValue(False)

        self.comparisonCheck = wx.CheckBox(id=wxID_VPCHECKERBOAFRAMECOMPARISONCHECK,
              label='Export aligned alternative tabs (one XLSX per chromosome)',
              name='comparisonCheck', parent=self.operationPanel,
              pos=wx.Point(3, 158), size=wx.Size(1024, 25), style=0)
        self.comparisonCheck.SetToolTip('Export one review XLSX per chromosome beside the report.\nAligned tabs show two rows per person and metrics below; black labels stay fixed.\nShow score increases up to +5, or +2 if that chromosome has an improvement; all improvements and ties stay visible.\nAdds a separate search even if report hypotheses are off; available for assigned workbooks.')
        self.comparisonCheck.SetValue(False)

        self.layoutPanel = wx.ScrolledWindow(id=wxID_VPCHECKERBOAFRAMELAYOUTPANEL,
              name='layoutPanel', parent=self.checkerBook, pos=wx.Point(0, 0),
              size=wx.Size(1030, 422), style=wx.TAB_TRAVERSAL)

        self.nameColumnLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMENAMECOLUMNLABEL,
              label='Sibling-name column (blank: auto)', name='nameColumnLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 3), size=wx.Size(390,
              25), style=0)

        self.nameColumnText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMENAMECOLUMNTEXT,
              name='nameColumnText', parent=self.layoutPanel, pos=wx.Point(399,
              3), size=wx.Size(628, 25), style=0, value='')
        self.nameColumnText.SetToolTip('Excel column containing sibling names.\nLeave blank for automatic detection.\nEnter column letters or a 1-based number, for example G or 7.')

        self.firstColumnLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEFIRSTCOLUMNLABEL,
              label='First phase-block column (blank: auto)',
              name='firstColumnLabel', parent=self.layoutPanel, pos=wx.Point(3,
              34), size=wx.Size(390, 25), style=0)

        self.firstColumnText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEFIRSTCOLUMNTEXT,
              name='firstColumnText', parent=self.layoutPanel, pos=wx.Point(399,
              34), size=wx.Size(628, 25), style=0, value='')
        self.firstColumnText.SetToolTip('Excel column containing the first phase block.\nLeave blank for automatic detection.\nEnter column letters or a 1-based number, for example H or 8.')

        self.rpRowLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMERPROWLABEL,
              label='RP row (blank: auto; label at RIGHT edge)',
              name='rpRowLabel', parent=self.layoutPanel, pos=wx.Point(3, 65),
              size=wx.Size(390, 25), style=0)

        self.rpRowText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMERPROWTEXT,
              name='rpRowText', parent=self.layoutPanel, pos=wx.Point(399, 65),
              size=wx.Size(628, 25), style=0, value='')
        self.rpRowText.SetToolTip('Worksheet row containing recombination-point labels.\nLeave blank for automatic detection; row numbers start at 1.\nEach label is interpreted at the right edge of its block.')

        self.firstRowLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEFIRSTROWLABEL,
              label='First sibling track row (blank: auto)',
              name='firstRowLabel', parent=self.layoutPanel, pos=wx.Point(3,
              96), size=wx.Size(390, 25), style=0)

        self.firstRowText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEFIRSTROWTEXT,
              name='firstRowText', parent=self.layoutPanel, pos=wx.Point(399,
              96), size=wx.Size(628, 25), style=0, value='')
        self.firstRowText.SetToolTip('Worksheet row containing the first sibling maternal track.\nThe paternal track is on the following row.\nLeave blank for automatic detection; row numbers start at 1.')

        self.siblingsLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMESIBLINGSLABEL,
              label='Sibling count (blank: auto)', name='siblingsLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 127), size=wx.Size(390,
              25), style=0)

        self.siblingsText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMESIBLINGSTEXT,
              name='siblingsText', parent=self.layoutPanel, pos=wx.Point(399,
              127), size=wx.Size(628, 25), style=0, value='')
        self.siblingsText.SetToolTip('Number of full siblings represented in the phase tracks.\nLeave blank for automatic detection.\nCount siblings, rather than maternal and paternal rows separately.')

        self.strideLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMESTRIDELABEL,
              label='Rows per sibling (including spacer)', name='strideLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 158), size=wx.Size(390,
              25), style=0)

        self.strideText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMESTRIDETEXT,
              name='strideText', parent=self.layoutPanel, pos=wx.Point(399,
              158), size=wx.Size(628, 25), style=0, value='3')
        self.strideText.SetToolTip('Number of worksheet rows between successive siblings.\nDefault: 3, including any spacer row; minimum: 2.\nEach sibling has a maternal row followed by a paternal row.')

        self.digitWidthLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEDIGITWIDTHLABEL,
              label='Excel digit width (pixels)', name='digitWidthLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 189), size=wx.Size(390,
              25), style=0)

        self.digitWidthText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEDIGITWIDTHTEXT,
              name='digitWidthText', parent=self.layoutPanel, pos=wx.Point(399,
              189), size=wx.Size(628, 25), style=0, value='7.0')
        self.digitWidthText.SetToolTip('Digit width in pixels used to convert Excel column widths.\nDefault: 7.0; enter a positive finite number.\nThis affects plot alignment and is not a DNA evidence threshold.')

        self.axisLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEAXISLABEL,
              label='RP alignment axis', name='axisLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 220), size=wx.Size(390,
              25), style=0)

        self.axisChoice = wx.Choice(choices=['auto', 'snp-rank', 'physical'],
              id=wxID_VPCHECKERBOAFRAMEAXISCHOICE, name='axisChoice',
              parent=self.layoutPanel, pos=wx.Point(399, 220), size=wx.Size(628,
              23), style=0)
        self.axisChoice.SetToolTip('Choose how workbook blocks map to chromosome coordinates.\nAuto prefers spanning SNP-rank markers and otherwise uses physical coordinates.\nForce physical only for a confirmed linear physical plot; SNP-rank needs adequate markers.')
        self.axisChoice.SetSelection(0)

        self.groupLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEGROUPLABEL,
              label='Endpoint grouping tolerance (bp)', name='groupLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 251), size=wx.Size(390,
              25), style=0)

        self.groupText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEGROUPTEXT,
              name='groupText', parent=self.layoutPanel, pos=wx.Point(399, 251),
              size=wx.Size(628, 25), style=0, value='400000')
        self.groupText.SetToolTip('Tolerance in base pairs for grouping nearby segment endpoints.\nDefault: 400000; enter a nonnegative integer.\nUsed for coordinate mapping, not as a new IBD cutoff or exact RP location.')

        self.joinLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEJOINLABEL,
              label='Segment join tolerance (mapping only, bp)',
              name='joinLabel', parent=self.layoutPanel, pos=wx.Point(3, 282),
              size=wx.Size(390, 25), style=0)

        self.joinText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEJOINTEXT,
              name='joinText', parent=self.layoutPanel, pos=wx.Point(399, 282),
              size=wx.Size(628, 25), style=0, value='100000')
        self.joinText.SetToolTip('Maximum short interruption joined for coordinate mapping, in base pairs.\nDefault: 100000; enter a nonnegative integer.\nApplies to the same pair and segment type without changing saved segments.')

        self.padLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEPADLABEL,
              label='Additional RP padding (bp)', name='padLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 313), size=wx.Size(390,
              25), style=0)

        self.padText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEPADTEXT,
              name='padText', parent=self.layoutPanel, pos=wx.Point(399, 313),
              size=wx.Size(628, 25), style=0, value='100000')
        self.padText.SetToolTip('Extra uncertainty padding around recombination windows, in base pairs.\nDefault: 100000; enter a nonnegative integer.\nAvoids scoring uncertain edges without moving workbook RP labels.')

        self.mapInputLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEMAPINPUTLABEL,
              label='Optional SNP-map CSV override', name='mapInputLabel',
              parent=self.layoutPanel, pos=wx.Point(3, 344), size=wx.Size(390,
              25), style=0)

        self.mapInputText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEMAPINPUTTEXT,
              name='mapInputText', parent=self.layoutPanel, pos=wx.Point(399,
              344), size=wx.Size(532, 25), style=0, value='')
        self.mapInputText.SetToolTip('Optional coordinate CSV overriding automatically derived block cores.\nUse chromosome, column, start_bp and end_bp coordinates in the same genome build.\nNormally leave blank to use automatic workbook mapping.')

        self.browseMapButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSEMAPBUTTON,
              label='Browse...', name='browseMapButton',
              parent=self.layoutPanel, pos=wx.Point(937, 344), size=wx.Size(90,
              25), style=0)
        self.browseMapButton.SetToolTip('Browse for an optional coordinate-map CSV.\nIts coordinates override automatically derived block cores.\nUse the same genome build as the workbook and DNA evidence.')
        self.browseMapButton.Bind(wx.EVT_BUTTON, self.OnBrowseMap)

        self.mapOutputLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEMAPOUTPUTLABEL,
              label='Optional exported map filename (.csv)',
              name='mapOutputLabel', parent=self.layoutPanel, pos=wx.Point(3,
              375), size=wx.Size(390, 25), style=0)

        self.mapOutputText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEMAPOUTPUTTEXT,
              name='mapOutputText', parent=self.layoutPanel, pos=wx.Point(399,
              375), size=wx.Size(628, 25), style=0, value='')
        self.mapOutputText.SetToolTip('Optional filename for exporting the coordinate-map CSV.\nRelative filenames use the output folder; absolute paths override it.\nChoose a new filename: existing map files are not overwritten.')

        self.evidencePanel = wx.Panel(id=wxID_VPCHECKERBOAFRAMEEVIDENCEPANEL,
              name='evidencePanel', parent=self.checkerBook, pos=wx.Point(0, 0),
              size=wx.Size(1030, 422), style=wx.TAB_TRAVERSAL)

        self.evidenceLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEEVIDENCELABEL,
              label='Optional original DNA source', name='evidenceLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 3), size=wx.Size(390,
              25), style=0)

        self.evidenceChoice = wx.Choice(choices=['Workbook only',
              'Original files from VP config', 'Explicit original DNA folder',
              'Legacy raw genotype XLSX'],
              id=wxID_VPCHECKERBOAFRAMEEVIDENCECHOICE, name='evidenceChoice',
              parent=self.evidencePanel, pos=wx.Point(399, 3), size=wx.Size(628,
              23), style=0)
        self.evidenceChoice.SetToolTip('Choose workbook evidence alone or optional original genotype evidence.\nWorkbook only is the default; other modes use a VP config, DNA folder or legacy XLSX.\nOriginal-file scans reuse the Visual Phaser loader and cousin scanner.')
        self.evidenceChoice.SetSelection(0)

        self.dnaLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEDNALABEL,
              label='Original DNA folder', name='dnaLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 34), size=wx.Size(390,
              25), style=0)

        self.dnaText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEDNATEXT,
              name='dnaText', parent=self.evidencePanel, pos=wx.Point(399, 34),
              size=wx.Size(532, 25), style=0, value='')
        self.dnaText.SetToolTip('Original DNA folder for the explicit-folder evidence mode.\nUse the expected name_raw_dna files in the same genome build.\nThis overrides the config DNA folder; missing sibling files cause an error.')

        self.browseDnaButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSEDNABUTTON,
              label='Browse...', name='browseDnaButton',
              parent=self.evidencePanel, pos=wx.Point(937, 34), size=wx.Size(90,
              25), style=0)
        self.browseDnaButton.SetToolTip('Browse for the folder containing original DNA files.\nUsed in Explicit original DNA folder mode.\nAll required sibling files must be present in the same genome build.')
        self.browseDnaButton.Bind(wx.EVT_BUTTON, self.OnBrowseDna)

        self.rawLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMERAWLABEL,
              label='Legacy raw-genotype XLSX', name='rawLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 65), size=wx.Size(390,
              25), style=0)

        self.rawText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMERAWTEXT,
              name='rawText', parent=self.evidencePanel, pos=wx.Point(399, 65),
              size=wx.Size(532, 25), style=0, value='')
        self.rawText.SetToolTip('Legacy raw genotype XLSX for the legacy evidence mode.\nThis is an alternative to loading original DNA files.\nLeave blank when using workbook-only or original-file evidence.')

        self.browseRawButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSERAWBUTTON,
              label='Browse...', name='browseRawButton',
              parent=self.evidencePanel, pos=wx.Point(937, 65), size=wx.Size(90,
              25), style=0)
        self.browseRawButton.SetToolTip('Browse for a legacy raw genotype XLSX workbook.\nUsed only in Legacy raw genotype XLSX mode.\nThis is optional when using other evidence modes.')
        self.browseRawButton.Bind(wx.EVT_BUTTON, self.OnBrowseRaw)

        self.constraintsLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMECONSTRAINTSLABEL,
              label='Optional cousin constraints JSON', name='constraintsLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 96), size=wx.Size(390,
              25), style=0)

        self.constraintsText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMECONSTRAINTSTEXT,
              name='constraintsText', parent=self.evidencePanel,
              pos=wx.Point(399, 96), size=wx.Size(532, 25), style=0, value='')
        self.constraintsText.SetToolTip('Optional JSON describing known-cousin grandparent constraints.\nAssociate relatives with grandparent labels or allowed alternatives.\nConstraints apply to supported matching intervals; an absent match is not negative evidence.')

        self.browseConstraintsButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSECONSTRAINTSBUTTON,
              label='Browse...', name='browseConstraintsButton',
              parent=self.evidencePanel, pos=wx.Point(937, 96), size=wx.Size(90,
              25), style=0)
        self.browseConstraintsButton.SetToolTip('Browse for a known-cousin constraints JSON file.\nUse the checker constraint schema to describe relatives and allowed grandparents.\nMatching evidence constrains supported intervals only.')
        self.browseConstraintsButton.Bind(wx.EVT_BUTTON,
              self.OnBrowseConstraints)

        self.clusterLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMECLUSTERLABEL,
              label='SNP conflict cluster gap (bp)', name='clusterLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 127), size=wx.Size(390,
              25), style=0)

        self.clusterText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMECLUSTERTEXT,
              name='clusterText', parent=self.evidencePanel, pos=wx.Point(399,
              127), size=wx.Size(628, 25), style=0, value='100000')
        self.clusterText.SetToolTip('Maximum gap between successive conflicting SNPs in a cluster, in base pairs.\nDefault: 100000; enter an integer of at least 1.\nUsed for raw-genotype diagnostics, not for detecting IBD segments.')

        self.minimumClusterLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEMINIMUMCLUSTERLABEL,
              label='Minimum conflicting SNPs per cluster',
              name='minimumClusterLabel', parent=self.evidencePanel,
              pos=wx.Point(3, 158), size=wx.Size(390, 25), style=0)

        self.minimumClusterText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEMINIMUMCLUSTERTEXT,
              name='minimumClusterText', parent=self.evidencePanel,
              pos=wx.Point(399, 158), size=wx.Size(628, 25), style=0,
              value='3')
        self.minimumClusterText.SetToolTip('Minimum conflicting SNP count needed for an error cluster.\nDefault: 3; enter an integer of at least 2.\nThis is a diagnostic threshold, not a calibrated confidence probability.')

        self.cousinCmLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMECOUSINCMLABEL,
              label='Minimum cousin segment (cM)', name='cousinCmLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 189), size=wx.Size(390,
              25), style=0)

        self.cousinCmText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMECOUSINCMTEXT,
              name='cousinCmText', parent=self.evidencePanel, pos=wx.Point(399,
              189), size=wx.Size(628, 25), style=0, value='7.0')
        self.cousinCmText.SetToolTip('Minimum accepted known-cousin IBD segment length, in centimorgans.\nDefault: 7.0; enter a nonnegative number.\nNew scans also obey any stricter configured Visual Phaser scanner cutoffs.')

        self.cousinSnpsLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMECOUSINSNPSLABEL,
              label='Minimum cousin segment SNPs', name='cousinSnpsLabel',
              parent=self.evidencePanel, pos=wx.Point(3, 220), size=wx.Size(390,
              25), style=0)

        self.cousinSnpsText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMECOUSINSNPSTEXT,
              name='cousinSnpsText', parent=self.evidencePanel,
              pos=wx.Point(399, 220), size=wx.Size(628, 25), style=0,
              value='200')
        self.cousinSnpsText.SetToolTip('Minimum SNP count in an accepted known-cousin IBD segment.\nDefault: 200; enter an integer of at least 1.\nNew scans also obey any stricter configured Visual Phaser scanner cutoffs.')

        self.inferencePanel = wx.Panel(id=wxID_VPCHECKERBOAFRAMEINFERENCEPANEL,
              name='inferencePanel', parent=self.checkerBook, pos=wx.Point(0,
              0), size=wx.Size(1030, 422), style=wx.TAB_TRAVERSAL)

        self.transitionLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMETRANSITIONLABEL,
              label='Refinement transition prior', name='transitionLabel',
              parent=self.inferencePanel, pos=wx.Point(3, 3), size=wx.Size(390,
              25), style=0)

        self.transitionChoice = wx.Choice(choices=['bherer_sex_specific',
              'bherer_sex_average', 'fixed'],
              id=wxID_VPCHECKERBOAFRAMETRANSITIONCHOICE,
              name='transitionChoice', parent=self.inferencePanel,
              pos=wx.Point(399, 3), size=wx.Size(628, 23), style=0)
        self.transitionChoice.SetToolTip('Choose the transition prior used by the existing refinement algorithm.\nDefault: sex-specific Bherer maps; sex-average and fixed priors are alternatives.\nTransition costs are not calibrated confidence probabilities.')
        self.transitionChoice.SetSelection(0)

        self.archiveLabel = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEARCHIVELABEL,
              label='Optional Bhérer map archive override', name='archiveLabel',
              parent=self.inferencePanel, pos=wx.Point(3, 34), size=wx.Size(390,
              25), style=0)

        self.archiveText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEARCHIVETEXT,
              name='archiveText', parent=self.inferencePanel, pos=wx.Point(399,
              34), size=wx.Size(532, 25), style=0, value='')
        self.archiveText.SetToolTip('Optional compatible Bherer recombination-map archive.\nLeave blank to use the shipped Build 37 archive.\nUse a compatible .tar.gz map archive in the same genome build.')

        self.browseArchiveButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEBROWSEARCHIVEBUTTON,
              label='Browse...', name='browseArchiveButton',
              parent=self.inferencePanel, pos=wx.Point(937, 34),
              size=wx.Size(90, 25), style=0)
        self.browseArchiveButton.SetToolTip('Browse for a compatible Bherer map archive (.tar.gz).\nLeave the archive field blank to use the shipped Build 37 maps.\nThe map genome build must agree with the evidence.')
        self.browseArchiveButton.Bind(wx.EVT_BUTTON, self.OnBrowseArchive)

        self.runButton = wx.Button(id=wxID_VPCHECKERBOAFRAMERUNBUTTON,
              label='Run', name='runButton', parent=self, pos=wx.Point(6, 582),
              size=wx.Size(75, 28), style=0)
        self.runButton.SetToolTip('Validate the current settings and start the checker subprocess.\nThe source workbook stays unchanged; results use new output paths.\nOriginal-DNA evidence can take longer to scan.')
        self.runButton.Bind(wx.EVT_BUTTON, self.OnRun)

        self.stopButton = wx.Button(id=wxID_VPCHECKERBOAFRAMESTOPBUTTON,
              label='Stop', name='stopButton', parent=self, pos=wx.Point(87,
              582), size=wx.Size(75, 28), style=0)
        self.stopButton.SetToolTip('Cancel this checker run and its owned child processes.\nWait for cancellation to finish before starting another run.\nPartial outputs are not offered as completed results.')
        self.stopButton.Bind(wx.EVT_BUTTON, self.OnStop)

        self.openReportButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEOPENREPORTBUTTON,
              label='Open report', name='openReportButton', parent=self,
              pos=wx.Point(168, 582), size=wx.Size(85, 28), style=0)
        self.openReportButton.SetToolTip('Open the completed report from the current run.\nUses the default application for its file type.\nAvailable when a completed report has been confirmed.')
        self.openReportButton.Bind(wx.EVT_BUTTON, self.OnOpenReport)

        self.openWorkbookButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEOPENWORKBOOKBUTTON,
              label='Open refined workbook', name='openWorkbookButton',
              parent=self, pos=wx.Point(259, 582), size=wx.Size(146, 28),
              style=0)
        self.openWorkbookButton.SetToolTip('Open the new refined workbook from the completed run.\nUses the default application for XLSX files.\nAvailable only when the run produced a confirmed workbook copy.')
        self.openWorkbookButton.Bind(wx.EVT_BUTTON, self.OnOpenWorkbook)

        self.openFolderButton = wx.Button(id=wxID_VPCHECKERBOAFRAMEOPENFOLDERBUTTON,
              label='Open output folder', name='openFolderButton', parent=self,
              pos=wx.Point(411, 582), size=wx.Size(123, 28), style=0)
        self.openFolderButton.SetToolTip('Open the completed report output folder.\nThis contains the report and the run log.\nAvailable after the current run has a confirmed report.')
        self.openFolderButton.Bind(wx.EVT_BUTTON, self.OnOpenFolder)

        self.copyButton = wx.Button(id=wxID_VPCHECKERBOAFRAMECOPYBUTTON,
              label='Copy command line', name='copyButton', parent=self,
              pos=wx.Point(540, 582), size=wx.Size(129, 28), style=0)
        self.copyButton.SetToolTip('Copy the checker command to the clipboard.\nUses the current run command or the next run settings.\nCopying the command does not execute it.')
        self.copyButton.Bind(wx.EVT_BUTTON, self.OnCopyCommand)

        self.restoreButton = wx.Button(id=wxID_VPCHECKERBOAFRAMERESTOREBUTTON,
              label='Restore advanced defaults', name='restoreButton',
              parent=self.inferencePanel, pos=wx.Point(3, 131),
              size=wx.Size(1024, 28), style=0)
        self.restoreButton.SetToolTip('Restore the advanced layout and algorithm settings to defaults.\nKeeps the selected files, output names and operation.\nReview the restored settings before starting another run.')
        self.restoreButton.Bind(wx.EVT_BUTTON, self.OnRestoreDefaults)

        self.safetyText = wx.StaticText(id=wxID_VPCHECKERBOAFRAMESAFETYTEXT,
              label='Input is never overwritten. Existing populated assignments and RPs are retained; proposed changes require review.',
              name='safetyText', parent=self, pos=wx.Point(3, 459),
              size=wx.Size(1038, 60), style=0)

        self.inferenceText = wx.StaticText(id=wxID_VPCHECKERBOAFRAMEINFERENCETEXT,
              label='Logical confidence and score margins are not calibrated probabilities. Black-font anchors remain unchanged. Optional DNA/cousin inputs are not required.',
              name='inferenceText', parent=self.inferencePanel, pos=wx.Point(3,
              65), size=wx.Size(1024, 60), style=0)

        self.pathsText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEPATHSTEXT,
              name='pathsText', parent=self, pos=wx.Point(3, 525),
              size=wx.Size(1038, 48),
              style=int(wx.TE_MULTILINE) | int(wx.TE_READONLY), value='')
        self.pathsText.SetToolTip('Preview of the effective input and output paths.\nRelative output filenames are resolved against the selected folder.\nCompleted runs show their actual output paths.')

        self.outputText = wx.TextCtrl(id=wxID_VPCHECKERBOAFRAMEOUTPUTTEXT,
              name='outputText', parent=self, pos=wx.Point(3, 619),
              size=wx.Size(1038, 139),
              style=int(wx.TE_MULTILINE) | int(wx.TE_READONLY), value='')
        self.outputText.SetToolTip('Live checker output and diagnostic messages.\nThe display is capped to keep the GUI responsive.\nFull process output is saved in a timestamped RunLog beside the report.')

        self._init_coll_checkerBook_Pages(self.checkerBook)

        self._init_sizers()

    def __init__(self, parent):
        self._init_ctrls(parent)
        self.runner = CheckerRunner(dispatch=wx.CallAfter, on_cancel_error=self._on_stop_error)
        self.current_spec = None
        self.current_result = None
        self._close_when_done = False
        self._loading = False
        self.safetyText.Wrap(990)
        self.inferenceText.Wrap(990)
        self.checkerBook.SetMinSize(wx.Size(800, 300))
        self.outputText.SetMinSize(wx.Size(-1, 100))
        self.layoutPanel.SetScrollRate(0, 20)
        self.layoutPanel.FitInside()
        self._load_values(defaults())
        for control in (self.inputText, self.folderText, self.workbookText, self.reportText):
            control.Bind(wx.EVT_TEXT, self.OnOptionsChanged)
        self.operationChoice.Bind(wx.EVT_CHOICE, self.OnOptionsChanged)
        self.evidenceChoice.Bind(wx.EVT_CHOICE, self.OnOptionsChanged)
        self.formatChoice.Bind(wx.EVT_CHOICE, self.OnFormatChanged)
        self.comparisonCheck.Bind(wx.EVT_CHECKBOX, self.OnOptionsChanged)
        self._set_busy(False)
        self._refresh_paths()
        self.SetMinSize(wx.Size(960, 780))

    def _parameter_controls(self):
        return {
            'name_column': self.nameColumnText, 'first_segment_column': self.firstColumnText,
            'rp_row': self.rpRowText, 'first_sibling_row': self.firstRowText,
            'siblings': self.siblingsText, 'stride': self.strideText,
            'digit_width': self.digitWidthText, 'rp_axis': self.axisChoice,
            'rp_group_bp': self.groupText, 'segment_join_bp': self.joinText,
            'rp_pad_bp': self.padText, 'snp_cluster_bp': self.clusterText,
            'snp_min_cluster': self.minimumClusterText, 'cousin_min_cm': self.cousinCmText,
            'cousin_min_snps': self.cousinSnpsText, 'refine_transition_mode': self.transitionChoice,
        }

    def _selected_paths(self):
        source = Path(self.inputText.GetValue().strip()).expanduser().resolve()
        folder = Path(self.folderText.GetValue().strip()).expanduser() if self.folderText.GetValue().strip() else source.parent
        folder = folder.resolve()
        default_name = source.stem + '_refined.xlsx'
        name = self.workbookText.GetValue().strip() or default_name
        output = folder / name
        if name == default_name:
            output = unique_path(output)
        report = unique_path(folder / (self.reportText.GetValue().strip() or 'check_result.md'))
        if self.comparisonCheck.GetValue():
            report = unique_comparison_report(report)
        return source, folder, output, report

    def _read_options(self):
        if not self.inputText.GetValue().strip():
            raise ValueError('Select an input XLSX workbook.')
        source, folder, output, report = self._selected_paths()
        values = defaults()
        values.update(input=str(source), log=str(report), report_format=self.formatChoice.GetStringSelection(),
                      check_only=self.operationChoice.GetSelection() != 0,
                      unphased=self.operationChoice.GetSelection() == 2,
                      output=str(output) if self.operationChoice.GetSelection() == 0 else None,
                      no_images=not self.imagesCheck.GetValue(), no_table_check=not self.tablesCheck.GetValue(),
                      no_hypotheses=not self.hypothesesCheck.GetValue(), strict=self.strictCheck.GetValue(),
                      comparison_workbooks=self.comparisonCheck.GetValue())
        for key, control in self._parameter_controls().items():
            value = control.GetStringSelection() if isinstance(control, wx.Choice) else control.GetValue().strip()
            values[key] = value if value != '' else None
        for key, control in (('vp_config', self.configText), ('cousin_constraints', self.constraintsText),
                             ('raw_snps', self.rawText), ('dna_dir', self.dnaText),
                             ('snp_map', self.mapInputText), ('refine_bherer_map', self.archiveText)):
            values[key] = control.GetValue().strip() or None
        export = self.mapOutputText.GetValue().strip()
        values['write_snp_map'] = str(folder / export) if export else None
        mode = self.evidenceChoice.GetSelection()
        if mode == 0:
            values.update(raw_snps=None, dna_dir=None, config_only=bool(values['vp_config']))
        elif mode == 1:
            if not values['vp_config']:
                raise ValueError('Select a trusted VP config or choose Workbook only.')
            values.update(raw_snps=None, dna_dir=None, config_only=False)
        elif mode == 2:
            if not values['dna_dir']:
                raise ValueError('Select an original DNA folder or choose Workbook only.')
            values.update(raw_snps=None, config_only=False)
        elif mode == 3:
            if not values['raw_snps']:
                raise ValueError('Select a raw-genotype XLSX or choose Workbook only.')
            values.update(dna_dir=None, config_only=bool(values['vp_config']))
        return CheckerRunOptions(values)

    def _load_values(self, values):
        if values.get('report_format') not in (None, 'markdown', 'text'):
            raise ValueError('The GUI supports prioritized markdown/text reports. Use the CLI for explicit legacy audit formats.')
        self._loading = True
        for key, control in self._parameter_controls().items():
            value = values.get(key, defaults().get(key))
            if isinstance(control, wx.Choice):
                control.SetStringSelection(str(value))
            else:
                control.SetValue('' if value is None else str(value))
        for key, control in (('input', self.inputText), ('vp_config', self.configText),
                             ('raw_snps', self.rawText), ('dna_dir', self.dnaText),
                             ('cousin_constraints', self.constraintsText), ('snp_map', self.mapInputText),
                             ('write_snp_map', self.mapOutputText), ('refine_bherer_map', self.archiveText)):
            control.SetValue(str(values.get(key) or ''))
        report = Path(str(values.get('log') or 'check_result.md'))
        output = Path(str(values['output'])) if values.get('output') else None
        self.folderText.SetValue(str(report.parent) if report.is_absolute() else '')
        self.reportText.SetValue(report.name)
        self.workbookText.SetValue((output.name if output.parent == report.parent else str(output)) if output else '')
        self.formatChoice.SetStringSelection(values.get('report_format') or ('markdown' if report.suffix.lower() == '.md' else 'text'))
        self.operationChoice.SetSelection(2 if values.get('unphased') else 1 if values.get('check_only') else 0)
        self.evidenceChoice.SetSelection(3 if values.get('raw_snps') else 2 if values.get('dna_dir') else
                                        1 if values.get('vp_config') and not values.get('config_only') else 0)
        self.imagesCheck.SetValue(not values.get('no_images', False))
        self.tablesCheck.SetValue(not values.get('no_table_check', False))
        self.hypothesesCheck.SetValue(not values.get('no_hypotheses', False))
        self.strictCheck.SetValue(values.get('strict', False))
        self.comparisonCheck.SetValue(values.get('comparison_workbooks', False))
        self._loading = False

    def _refresh_paths(self):
        assigned = self.operationChoice.GetSelection() != 2
        self.comparisonCheck.Enable(assigned)
        if not assigned:
            self.comparisonCheck.SetValue(False)
        mode = self.evidenceChoice.GetSelection()
        self.dnaText.Enable(mode == 2)
        self.browseDnaButton.Enable(mode == 2)
        self.rawText.Enable(mode == 3)
        self.browseRawButton.Enable(mode == 3)
        self.workbookText.Enable(self.operationChoice.GetSelection() == 0)
        if self.inputText.GetValue().strip():
            source, folder, output, report = self._selected_paths()
            self.pathsText.SetValue('Report: {}\nWorkbook: {}'.format(report,
                output if self.operationChoice.GetSelection() == 0 else 'no refined copy'))
            if self.comparisonCheck.GetValue():
                self.pathsText.AppendText('\nChromosome comparisons: ' + str(comparison_directory(report)))
        else:
            self.pathsText.SetValue('Select a workbook. Optional original DNA and cousin files are not required.')

    def _set_busy(self, busy):
        self.checkerBook.Enable(not busy)
        self.runButton.Enable(not busy)
        self.stopButton.Enable(busy)
        for name in ('openItem', 'loadItem', 'saveItem', 'runItem'):
            self.menuBar.Enable(globals()['wxID_VPCHECKERBOAFRAME' + name.upper()], not busy)
        self.menuBar.Enable(wxID_VPCHECKERBOAFRAMESTOPITEM, busy)
        result = self.current_result
        ready = not busy and result is not None and result.status in ('completed', 'findings')
        self.openReportButton.Enable(bool(ready and result is not None and result.report and result.report.is_file()))
        self.openWorkbookButton.Enable(bool(ready and result is not None and result.workbook and result.workbook.is_file()))
        self.openFolderButton.Enable(bool(ready and result is not None and result.report))
        if not busy:
            self._refresh_paths()

    def OnOptionsChanged(self, event):
        if not self._loading:
            self._refresh_paths()
        event.Skip()

    def OnFormatChanged(self, event):
        path = Path(self.reportText.GetValue().strip() or 'check_result.md')
        self.reportText.SetValue(str(path.with_suffix('.md' if self.formatChoice.GetStringSelection() == 'markdown' else '.txt')))
        event.Skip()

    def _browse_file(self, control, title, wildcard):
        dialog = wx.FileDialog(self, title, wildcard=wildcard, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        try:
            if dialog.ShowModal() == wx.ID_OK:
                control.SetValue(dialog.GetPath())
                return True
        finally:
            dialog.Destroy()
        return False

    def _browse_directory(self, control, title):
        dialog = wx.DirDialog(self, title)
        try:
            if dialog.ShowModal() == wx.ID_OK:
                control.SetValue(dialog.GetPath())
        finally:
            dialog.Destroy()

    def OnBrowseInput(self, event):
        if self._browse_file(self.inputText, 'Select Visual Phaser workbook', 'Excel workbook (*.xlsx)|*.xlsx'):
            source = Path(self.inputText.GetValue())
            if not self.folderText.GetValue().strip():
                self.folderText.SetValue(str(source.parent))
            self.workbookText.SetValue(source.stem + '_refined.xlsx')
            self._refresh_paths()

    def OnBrowseFolder(self, event):
        self._browse_directory(self.folderText, 'Select output folder')

    def OnBrowseConfig(self, event):
        self._browse_file(self.configText, 'Select trusted VP config (executes at Run)', 'Python config (*.py)|*.py')

    def OnBrowseDna(self, event):
        self._browse_directory(self.dnaText, 'Select original DNA folder')

    def OnBrowseRaw(self, event):
        self._browse_file(self.rawText, 'Select raw-genotype workbook', 'Excel workbook (*.xlsx)|*.xlsx')

    def OnBrowseConstraints(self, event):
        self._browse_file(self.constraintsText, 'Select cousin constraints', 'JSON (*.json)|*.json')

    def OnBrowseMap(self, event):
        self._browse_file(self.mapInputText, 'Select SNP map override', 'CSV (*.csv)|*.csv')

    def OnBrowseArchive(self, event):
        self._browse_file(self.archiveText, 'Select Bhérer archive', 'Map archive (*.tar.gz)|*.tar.gz|All files|*.*')

    def OnRestoreDefaults(self, event):
        # Restore algorithm/layout defaults without clearing paths or operation.
        values = defaults()
        for key, control in self._parameter_controls().items():
            value = values[key]
            if isinstance(control, wx.Choice):
                control.SetStringSelection(str(value))
            else:
                control.SetValue('' if value is None else str(value))

    def OnLoadProfile(self, event):
        dialog = wx.FileDialog(self, 'Load checker profile', wildcard='JSON (*.json)|*.json', style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        try:
            if dialog.ShowModal() == wx.ID_OK:
                self._load_values(load_profile(dialog.GetPath()).values)
                self._refresh_paths()
        except Exception as error:
            self._show_error(error)
        finally:
            dialog.Destroy()

    def OnSaveProfile(self, event):
        dialog = wx.FileDialog(self, 'Save checker profile', defaultFile='VP_Checker_Config.json',
                               wildcard='JSON (*.json)|*.json', style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        try:
            if dialog.ShowModal() == wx.ID_OK:
                save_profile(dialog.GetPath(), self._read_options())
        except Exception as error:
            self._show_error(error)
        finally:
            dialog.Destroy()

    def _show_error(self, error):
        self.statusBar.SetStatusText('Validation / input error: ' + str(error))
        wx.MessageBox(str(error), 'Visual Phaser checker', wx.OK | wx.ICON_ERROR)

    def OnRun(self, event):
        if self.runner.running:
            return
        self.current_result = None
        self.current_spec = None
        self.outputText.SetValue('')
        self._set_busy(False)
        try:
            options = self._read_options()
            self.statusBar.SetStatusText('Validating')
            self.current_result = None
            self.outputText.SetValue('')
            self.current_spec = self.runner.start(options, self._on_output, self._on_complete)
            self._set_busy(True)
            self.pathsText.SetValue('Report: {}\nWorkbook: {}'.format(self.current_spec.report, self.current_spec.workbook or 'report only'))
            if self.current_spec.comparison_dir:
                self.pathsText.AppendText('\nChromosome comparisons: ' + str(self.current_spec.comparison_dir))
            self.statusBar.SetStatusText('Running')
        except Exception as error:
            self._set_busy(False)
            self._show_error(error)

    def _on_output(self, text):
        self.outputText.AppendText(text)
        if self.outputText.GetLastPosition() > 2000000:
            self.outputText.Remove(0, self.outputText.GetLastPosition() - 1000000)

    def _on_complete(self, result):
        self.current_result = result
        self._set_busy(False)
        summary = result.status.title()
        if result.status == 'findings':
            summary = 'Completed with findings'
        if result.filled_cells is not None:
            summary += '; {} blank cells written'.format(result.filled_cells)
        if result.report:
            summary += '; report: ' + str(result.report)
        if result.comparisons:
            summary += '; {} chromosome comparison workbooks'.format(len(result.comparisons))
        if result.error:
            summary += '; ' + result.error
        self.statusBar.SetStatusText(summary)
        self.pathsText.SetValue('Report: {}\nWorkbook: {}\nRun log: {}'.format(
            result.report or 'not available for this run', result.workbook or 'not available for this run', result.log or 'not available'))
        if result.comparisons:
            self.pathsText.AppendText('\nChromosome comparisons: ' + str(result.comparisons[0].parent))
        if self._close_when_done:
            self.Destroy()

    def OnStop(self, event):
        if self.runner.running:
            self.statusBar.SetStatusText('Stopping')
            self.stopButton.Enable(False)
            self.runner.cancel()

    def _on_stop_error(self, error):
        if not self.runner.running:
            return
        self._close_when_done = False
        self.stopButton.Enable(self.runner.running)
        self.statusBar.SetStatusText('Could not stop checker; run remains active: ' + error)

    def _open_result(self, path):
        try:
            if path:
                open_path(path)
        except Exception as error:
            self._show_error(error)

    def OnOpenReport(self, event):
        if self.current_result:
            self._open_result(self.current_result.report)

    def OnOpenWorkbook(self, event):
        if self.current_result:
            self._open_result(self.current_result.workbook)

    def OnOpenFolder(self, event):
        if self.current_result and self.current_result.report:
            self._open_result(self.current_result.report.parent)

    def OnCopyCommand(self, event):
        try:
            spec = self.current_spec if self.runner.running else prepare_run(self._read_options())
            if spec is None:
                raise ValueError('No current run command is available.')
            if wx.TheClipboard.Open():
                try:
                    wx.TheClipboard.SetData(wx.TextDataObject(subprocess.list2cmdline(spec.command)))
                finally:
                    wx.TheClipboard.Close()
        except Exception as error:
            self._show_error(error)

    def OnDocumentation(self, event):
        self._open_result(Path(__file__).resolve().parent / 'tools' / 'visual_phasing_checker.md')

    def OnAbout(self, event):
        wx.MessageBox('Visual Phaser Workbook Checker\nPrioritized reports and conservative blank fills.\nSource workbook retained.',
                      'About', wx.OK | wx.ICON_INFORMATION)

    def OnExit(self, event):
        self.Close()

    def OnClose(self, event):
        if self.runner.running:
            answer = wx.MessageBox('Stop the current checker process tree and close when it exits?',
                                   'Checker running', wx.YES_NO | wx.ICON_QUESTION)
            if answer == wx.YES:
                self._close_when_done = True
                self.OnStop(event)
            if event.CanVeto():
                event.Veto()
            return
        self.Destroy()


class VPCheckerBoaApp(wx.App):
    def OnInit(self):
        self.main = create(None)
        self.main.Show()
        self.SetTopWindow(self.main)
        return True


if __name__ == '__main__':
    app = VPCheckerBoaApp(False)
    app.MainLoop()
