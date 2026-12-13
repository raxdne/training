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

import sys

import copy

import re

from datetime import timedelta, date, datetime, time, timezone

from icalendar import Calendar, Event, Alarm

from training import config as config
from training.duration import Duration
from training.titem import TItem

#
#
#

class Note(TItem):

    """ class for standalone notes """

    def __init__(self,s=None):

        """  """

        super().__init__()
        
        if s is not None and len(s) > 0:
            self.parse(s)


    def __repr__(self):

        strResult = f'{self.__class__.__name__}{self.title}({self.dt!r})'
        if self.hasDescription():
            strResult += f'.appendDescription({self.description!r})'

        return strResult


    def __str__(self):

        """  """

        if self.dt is None:
            strResult = ''
        elif isinstance(self.dt,date) or self.dt.time() == time(0):
            strResult = self.dt.strftime("%Y-%m-%d")
        else:
            strResult = self.dt.strftime("%Y-%m-%d %H:%M:%S")
            
        strResult += self.title + ' ' + self.getDescriptionString()

        return strResult


    def set(self,**kwargs):
        
        """ generic setter """
        
        for key, value in kwargs.items():
            if key in ['dt','title','description','color','scolor']:
                #print(f'trace: {key}={value} for {self.__class__.__name__}', file=sys.stderr)
                setattr(self, key, value)
            else:
                print(f'error: {key} not defined for {self.__class__.__name__} = {value}', file=sys.stderr)

        return self


    def parse(self,o):

        """  """
        
        # reset Note first
        self.set(dt=None,title=None,description=None)
        
        if o is None or not o:
            return False
        elif isinstance(o,str):
            return self.parse(o.split(';'))
        elif isinstance(o,list):
            if len(o) == 1:
                # title only
                self.set(title=o[0])
            elif len(o) > 1:
                self.set(dt=o[0],title=o[5],description=o[6:])
            return True
        else:
            return False


    def getDuration(self, skipType=None):

        """  """
        
        return Duration(0)


    def scale(self,f,p=None):

        """ returns a copy of self """

        r = self.dup()

        return r


    def stat(self, skipType=None):

        """  """
        
        return self


    def toStringShort(self):

        """  """

        return str(self) + self.getDescriptionString()


    def toHtmlTable(self):

        """  """

        return f'<div {config.getClass(__name__)} style="background-color: {self.color}">{self.getTitleXML()}{self.getDescriptionHTML()}</div>'


    def toCSV(self):

        """  """

        return f'{self.dt.strftime("%Y-%m-%d")};;;;{self.title}{self.getDescriptionString()}\n'


    def toSVG(self,x,y):

        """ returns SVG code for Note 'self' in a vertical Timeline """

        return f'<text x="{x + config.diagram_bar_height / 2}" y="{y + config.diagram_bar_height}">{self.title}{self.getDescriptionString()}<title>{str(self)}</title></text>\n'


    def toFreemindNode(self):

        """  """

        strResult = '<node FOLDED="true" LOCALIZED_STYLE_REF="default"'
        if self.color is not None:
            strResult += f' BACKGROUND_COLOR="{self.color}"'
        strResult += ' TEXT="' + self.getTitleXML() + '">'
        strResult += self.getDescriptionFreemind()
        strResult += '</node>'

        return strResult


    def to_ical(self,cal):

        """  """

        if isinstance(self.dt,datetime):
            event = Event()
            event.add('summary', self.getDescriptionString())

            if isinstance(self.dt,datetime):
                event.add('dtstart', self.dt.date())
                event.add('dtend', self.dt.date() + timedelta(days=1))
            else:
                event.add('dtstart', self.dt)
                event.add('dtend', self.dt + timedelta(days=1))
                
            event.add('dtstamp', datetime.now().astimezone(None))
            cal.add_component(event)


    def toSqlite(self):

        """  """

        strResult = ''

        return strResult


if __name__ == '__main__':

    print('Module Test: ' + __file__ + '\n')
    
    t = Note('TEST').appendDescription('First Test')
    t.setDate(date(2023,11,22))

    print(t)
    print(t.toHtmlTable())
