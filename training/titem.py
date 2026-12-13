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
        self.time = None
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


    @property
    def time(self):

        """ planned time """

        return self._pt


    @time.setter
    def time(self, a=None):

        """  """

        if isinstance(a,str):
            if a == 'sr':
                self._pt = 'sunrise'
                if config.sun is not None and isinstance(self.dt,datetime):
                    self._dt = config.sun.get_local_sunrise_time(self._dt) + timedelta(seconds=config.twilight)
            elif a == 'ss':
                self._pt = 'sunset'
                if config.sun is not None and isinstance(self.dt,datetime):
                    self._dt = config.sun.get_local_sunset_time(self._dt) - timedelta(seconds=config.twilight)
            else:
                self._pt = datetime.time.fromisoformat(a)
        else:
            if isinstance(a,int):
                # hours
                self._pt = time(hour=a)
            elif isinstance(a,time):
                self._pt = a
            else:
                self._pt = time(0)
                
            if isinstance(self.dt,datetime):
                # date is defined already
                self._dt = datetime.combine(self._dt.date(),self._pt).astimezone(None)


    def setClock(self,timeArg=None):

        """ legacy """

        self.time = timeArg

        return self


    @property
    def dt(self):

        """  """

        return self._dt


    @dt.setter
    def dt(self, *args):

        """  """

        if len(args) < 1 or args[0] is None or args[0] == '':
            pass
        elif args[0] == '+':
            # it's a combined unit (starts after its predecessor unit, same date)
            pass
        elif isinstance(args[0],tuple):
            if len(args[0]) < 1:
                print('error: date value missing', file=sys.stderr)
            elif isinstance(self._pt,time) and len(args[0]) > 0 and isinstance(args[0][0],datetime):
                self._dt = datetime.combine(args[0][0].date(),self._pt).astimezone(None)
            elif self._pt == 'sunrise' and len(args[0]) > 1 and isinstance(args[0][1],datetime):
                self._dt = args[0][1]
            elif self._pt == 'sunset' and len(args[0]) > 2 and isinstance(args[0][2],datetime):
                self._dt = args[0][2] - self.getDuration()
            elif isinstance(args[0][0],str) and args[0][0] == 'sr':
                self._pt = 'sunrise'
            elif isinstance(args[0][0],str) and args[0][0] == 'ss':
                self._pt = 'sunset'
            else:
                self._dt = args[0][0]
        elif isinstance(args[0],datetime):
            if self._pt is not None and args[0].time() == time(0):
                self._dt = datetime.combine(args[0].date(),self._pt).astimezone(None)
            else:
                self._dt = args[0]
        elif isinstance(args[0],date):
            self._dt = datetime.combine(args[0],time(0)).astimezone(None)
        elif isinstance(args[0],str):
            if args[0] == 'sr':
                self._pt = 'sunrise'
            elif args[0] == 'ss':
                self._pt = 'sunset'
            else:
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
                                self._pt = time.fromisoformat(m.group(1) + ':00')
                            else:
                                print('ignoring: ',args[0], file=sys.stderr)
        else:
            print('error: date ' + str(args[0]), file=sys.stderr)


    def setDate(self, *args):

        """ legacy """

        self.dt = args

        return self


    def setDateStr(self,strArg):

        """ legacy """

        self.dt = strArg

        return self


