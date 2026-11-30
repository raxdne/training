#
# Data Management for Physical Training
#
# Copyright (C) 2021,2022,2023,2026 by Alexander Tenbusch
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2, or (at your option)
# any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software Foundation,
# Inc., 59 Temple Place - Suite 330, Boston, MA 02111-1307, USA.  

import io
import os
from pathlib import Path
import sys
import math
import copy
import re

from abc import ABC, abstractmethod
from typing import final
from statistics import mean

from datetime import timedelta, date, datetime, time, timezone

from suntime import Sun

from icalendar import Calendar, Event, Alarm

from training import config as config
from training.tcore import TCore

#
#
#

class TItem(TCore):

    def __init__(self,t=''):

        """  """

        super().__init__(t)

        self._dt = None
        self.tPlan = None
        self.set(scolor = '#aaaaaa')
        self.marker = False


    def __repr__(self):

        return f'{self.__class__.__name__}({self.title!r},{self.description!r},{self.dt!r})'


    @abstractmethod
    def __str__(self):

        """  """
        
        pass


    @abstractmethod
    def stat(self, skipType=None):

        """  """

        pass


    @abstractmethod
    def toStringShort(self):

        """  """

        pass


    def toHtmlShort(self):

        """  """

        return f'<div {config.getClass(__name__)} style="background-color: {self.color}">{self.toStringShort()}</div>'


    def mark(self):

        """  """

        self.marker = True

        return self


    def isMarked(self):

        """  """

        return hasattr(self,'marker') and self.marker == True


    def setClock(self,timeArg=None):

        """  """

        self.tPlan = timeArg

        return True


    @property
    def dt(self):

        """  """

        return self._dt


    @dt.setter
    def dt(self, *args):

        """  """

        if args[0] is None or args[0] == '':
            pass
        elif args[0] == '+':
            # it's a combined unit (starts after its predecessor unit, same date)
            pass
        elif args[0] == 'sr':
            self.tPlan = 'sunrise'
        elif args[0] == 'ss':
            self.tPlan = 'sunset'
        elif isinstance(args[0],tuple):
            self.dt = args[0][0]
        elif isinstance(args[0],date):
            if self.tPlan is None:
                self._dt = datetime.combine(args[0],time(0)).astimezone(None)
            else:
                self._dt = datetime.combine(args[0],self.tPlan).astimezone(None)
        elif isinstance(args[0],datetime):
            if self.tPlan is not None and args[0].time() == time(0):
                self._dt = datetime.combine(args[0].date(),self.tPlan).astimezone(None)
            else:
                self._dt = args[0]
        elif isinstance(args[0],str):
            # canonical ISO Date+Time
            m = re.match(r'\s*([0-9]{4}-*[0-9]{2}-*[0-9]{2})[\sT]+([0-2][0-9]:*[0-5][0-9]:*[0-5][0-9])(\+[0-1]*[0-9])*\s*',args[0])
            if m is not None:
                try:
                    self._dt = datetime.fromisoformat(m.group(1) + 'T' + m.group(2)).astimezone(None)
                except ValueError as e:
                    print('error: ' + str(e), file=sys.stderr)
                    return False
            else:
                # german Date
                m = re.match(r'\b([0-9]{2})\.([0-9]{2})\.([0-9]{4})\b',args[0])
                if m is not None:
                    try:
                        self._dt = datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)),0,0,0).astimezone(None)
                    except ValueError as e:
                        print('error: ' + str(e), file=sys.stderr)
                        return False
                else:
                    # canonical ISO Date
                    m = re.match(r'\b([0-9]{4})-*([0-9]{2})-*([0-9]{2})\b',args[0])
                    if m is not None:
                        try:
                            self._dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),0,0,0).astimezone(None)
                        except ValueError as e:
                            print('error: ' + str(e), file=sys.stderr)
                            return False
                    else:
                        # plan time only
                        m = re.match(r'\b([0-2][0-9]:[0-5][0-9])\b',args[0])
                        if m is not None:
                            #print("time: ",m.group(1), file=sys.stderr)
                            self.tPlan = time.fromisoformat(m.group(1) + ':00')
                        else:
                            print('ignoring: ',args[0], file=sys.stderr)
        else:
            print('error: date ' + str(args[0]), file=sys.stderr)


    def setDate(self, *args):

        """ legacy """

        self.dt = args

        return None


    def setDateStr(self,strArg):

        """ legacy """

        self.dt = strArg

        return True


