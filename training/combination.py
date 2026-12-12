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
import re
import copy

from datetime import timedelta, date, datetime, time

from icalendar import Calendar, Event, Alarm

from training import config as config
from training.titem import TItem
from training.duration import Duration
from training.note import Note
from training.unit import Unit
from training.exerciseset import ExerciseSet
from training.pause import Pause

#
#
#

class Combination(TItem):

    def __init__(self,listArg=[],f=True):

        """  """

        super().__init__()

        self.setDescription()
        
        self.child = []
        self.logicAnd = f
        self.set(color = "#eeffee", scolor="#aaffaa")

        for o in listArg:
            if o is None or (not isinstance(o,Unit) and not isinstance(o,ExerciseSet) and not isinstance(o,Pause) and not isinstance(o,Note) and not isinstance(o,Combination)):
                print('error: ' + str(o), file=sys.stderr)
            else:
                self.child.append(o.dup())


    def __len__(self):

        return len(self.child)


    def __str__(self):

        """  """

        if self.logicAnd:
            strResult = 'Combination '
        else:
            strResult = 'Alternatives '

        strResult += self.getDuration().toString() + ' ' + self.title + ' ' + self.getDescriptionString() + '\n'

        for u in self.child:
            strResult += '\t + ' + str(u) + '\n'
        strResult += '\n'

        return strResult


    def set(self,**kwargs):
        
        """ generic setter """
        
        for key, value in kwargs.items():
            if key in ['dt','color','scolor','logicAnd','description','d','title']:
                setattr(self, key, value)
            else:
                print(f'error: {key} not defined for {self.__class__.__name__} = {value}', file=sys.stderr)

        return self


    def getRepetitions(self):

        """ returns the accumulated number of repetitions in a Circle """

        n = 0

        for c in self.child:
            if isinstance(c,Combination):
                n += c.getRepetitions()
            elif isinstance(c,ExerciseSet):
                n += c.repetitions

        return n


    def toStringShort(self):

        """  """

        # common date
        #strDate = ''

        strResult = ''

        for i in range(len(self.child)):
            if isinstance(self.child[i],Note):
                pass
            else:
                if i < 1:
                    pass
                elif self.logicAnd:
                    # Combination
                    strResult += ' & '
                else:
                    # Alternatives
                    strResult += ' | '
                strResult += self.child[i].toStringShort()

                #if not strDate and isinstance(self.child[i],Unit) and self.child[i].dt is not None:
                #    strDate = self.child[i].dt.strftime("%Y-%m-%d ")

        return f'({strResult} {self.title} {self.getDescriptionString()})'


    def updateValues(self,dictArg=None):

        """  """

        if dictArg is not None:
            for c in self.child:
                if isinstance(c,Unit) or isinstance(c,Combination):
                    c.updateValues(dictArg)

        return self


    def remove(self,p=None):

        """  """

        if p is not None:
            # whole combination using pattern
            l = []
            for u in self.child:
                if isinstance(u,Unit) and u.match(p):
                    pass
                elif isinstance(u,Pause):
                    pass
                else:
                    l.append(u)
                    
            self.child = l
            
        return self


    def append(self,o):

        """  """
        
        if isinstance(o,list):
            for e in o:
                self.child.append(e)
        else:
            self.child.append(o)
        
        return self


    def getNumberOfUnits(self, dt0=None, dt1=None):

        """  """

        intResult = 0

        for u in self.child:
            if u.dt is not None and ((dt0 is not None and u.dt.date() < dt0) or (dt1 is not None and dt1 < u.dt.date())):
                # u is out of interval
                pass 
            elif isinstance(u,Combination):
                intResult += u.getNumberOfUnits(dt0,dt1)
            elif isinstance(u,Unit) and u.isDefined():
                intResult += 1

        if intResult > 0 and not self.logicAnd:
            # there is minimum one Unit inside the interval, so count this as one Alternative
            intResult = 1

        return intResult


    def getRepresentativeAlternative(self, skipType=None):

        """ returns the representative Unit of this combination (longest duration) """

        r = None

        if not self.logicAnd:
            s_max = 0
            for u in self.child:
                if isinstance(u,Unit):
                    s = u.getDuration(skipType).total_seconds()
                    if s > s_max:
                        r = u
                        s_max = s
                elif isinstance(u,Combination):
                    q = u.getRepresentativeAlternative(skipType)
                    if q is not None:
                        s = q.getDuration().total_seconds()
                        if s > s_max:
                            r = q
                            s_max = s

        return r


    def getDuration(self, skipType=None):

        """ returns the calculated duration, if type is not matching 'skipType' """

        intResult = 0
        if len(self.child) < 1:
            pass
        elif self.logicAnd:
            for u in self.child:
                intResult += u.getDuration(skipType).total_seconds() + 15
        else:
            # Alternatives, calculate the numeric average
            i = 0
            for u in self.child:
                if isinstance(u,Unit):
                    if u.type is not None and (skipType is None or not re.match(skipType,u.type)):
                        # ignoring no types and skip pattern matches
                        intResult += u.d.total_seconds()
                        i += 1
                elif isinstance(u,Combination):
                    intResult += u.getDuration(skipType).total_seconds()
                    i += 1

            intResult = round(intResult/i)

        return Duration(intResult / 60)


    def scale(self,f,p=None):

        """ returns a scaled copy of self """

        r = self.dup()
        if f > 0.01 and abs(f - 1.0) > 0.01:
            for i in range(len(r.child)):
                if isinstance(r.child[i],Unit) or isinstance(r.child[i],ExerciseSet) or isinstance(r.child[i],Combination):
                    r.child[i] = r.child[i].scale(f,p)

        return r


    def stat(self, skipType=None):

        """  """

        listResult = []

        if self.logicAnd:
            for u in self.child:
                if isinstance(u,Combination) or isinstance(u,ExerciseSet) or (isinstance(u,Unit) and u.isDefined()):
                    listResult.extend(u.stat(skipType))
        else:
            if len(self.title) < 1:
                listResult.extend([[0, 0.0, self.getDuration(skipType).total_seconds() / 60, 'Alternatives']])
            else:
                listResult.extend([[0, 0.0, self.getDuration(skipType).total_seconds() / 60, self.title]])

        return listResult


    def toSqlite(self):

        """  """

        strResult = ''

        return strResult


    def toCSV(self):

        """  """

        strResult = ''
        for u in self.child:
            strResult += str(u) + ', '

        return strResult


    def toHtmlTable(self):

        """  """

        strResult = f'<div {config.getClass(__name__)}'
        if self.color is not None:
            strResult += f' style="background-color: {self.color}"'
        strResult += '>'

        if hasattr(self,'title') and len(self.title) > 0:
            strResult += self.title + ' ' + self.getDuration().toString()
        elif self.logicAnd:
            strResult += 'Combination: ' + self.getDuration().toString()
        else:
            strResult += 'Alternatives: ⌀ ' + self.getDuration().toString()

        strResult += self.getDescriptionHTML()

        if self.logicAnd:
            strResult += '<ol style="margin-block-start: 2px; margin-block-end: 2px;">'
        else:
            strResult += '<ol style="list-style-type: lower-latin; margin-block-start: 2px; margin-block-end: 2px;">'

        for u in self.child:
            strResult += '<li>' + u.toHtmlTable() + '</li>'
        strResult += '</ol>'

        strResult += '</div>'

        return strResult


    def toHtmlSheet(self,fImages=True,fDescription=True):

        """  """

        strResult = f'<table {config.getClass(__name__)}'
        if self.color is not None:
            strResult += ' style="background-color: {}"'.format(self.color)
        strResult += '>'

        strResult += '<tbody>'

        if hasattr(self,'title'):
            strResult += '<tr><th colspan="4">' + self.title + '</th></tr>'

        #strResult += self.getDescriptionHTML()
        t = timedelta(seconds=0)

        for u in self.child:
            if isinstance(u,Combination):
                # nested Combination
                strResult += '<tr><td>' + u.toHtmlSheet(fImages,fDescription) + '</td></tr>'
            elif isinstance(u,ExerciseSet):
                strResult += '<tr><td>' + str(t) + '</td>' + u.toHtmlSheet(fImages,fDescription) + '</tr>'
            elif isinstance(u,Pause):
                strResult += '<tr><td>' + str(t) + '</td><td>' + u.toHtmlTable() + '</td><td></td></tr>'
            else:
                strResult += '<tr><td>' + u.toHtmlTable() + '</td></tr>'
            t += u.getDuration() + timedelta(seconds=15)

        strResult += '<tr><td>' + str(t) + '</td><td>Duration</td><td></td></tr>'
                    
        strResult += '</tbody>'
        strResult += '</table>'

        return strResult


    def toHtmlFile(self,fImages=True,fDescription=True):

        """ returns html/body + content """

        strResult = '<!doctype html public "-//IETF//DTD HTML 4.0//EN">'

        strResult += "<html>"

        strResult += "<head>"

        strResult += '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>'

        strResult += "<title></title>"

        strResult += config.style

        strResult += config.script

        strResult += "</head>"

        strResult += "<body>" + self.toHtmlSheet(fImages,fDescription) + "</body>"

        strResult += "</html>"

        return strResult


    def toSVG(self,x,y):

        """ returns SVG code for Combination 'self' in a vertical Timeline """

        strResult = '<g>'

        x_i = x
        if self.logicAnd and not isinstance(self.child[0],ExerciseSet):
            for u in self.child:
                if isinstance(u,Combination) or isinstance(u,Unit) or isinstance(u,Pause):
                    strResult += u.toSVG(x_i,y)
                    x_i += u.getDuration().total_seconds() / 3600 * 25 * config.diagram_scale_dist
        else:
            s = self.getDuration().total_seconds()
            if s < 60:
                strResult += '<text x="{}" y="{}">{}<title>{}</title></text>\n'.format(x + config.diagram_bar_height / 2, y + config.diagram_bar_height, self.getDescriptionSVG(), str(self))
            else:
                strResult += '<rect fill="{}"'.format(self.color)

                bar_width = s / 3600 * 25 * config.diagram_scale_dist

                if self.isMarked():
                    strResult += ' stroke="red" stroke-width="1"'
                else:
                    strResult += ' stroke="black" stroke-width=".5"'

                strResult += ' height="{}" width="{:.0f}" x="{}" y="{}"'.format(config.diagram_bar_height, bar_width, x, y)
                strResult += '>'

                strResult += '<title>{} {}</title>'.format(self.toStringShort(), self.getDescriptionString())

                strResult += '</rect>\n'

                if self.isMarked():
                    strResult += '<text x="{}" y="{}">{}<title>{}</title></text>\n'.format(x + config.diagram_bar_height / 2 + bar_width, y + config.diagram_bar_height, self.getDescriptionString(), str(self))

        strResult += '</g>'

        return strResult


    def toFreemindNode(self):

        """  """

        strResult = ''

        if len(self.child) > 1:
            strResult = '<node'
            if self.color is not None:
                strResult += f' BACKGROUND_COLOR="{self.color}"'
            elif self.getNumberOfUnits() < 1:
                strResult += f' BACKGROUND_COLOR="#ffaaaa"'
            else:
                strResult += f' FOLDED="true"'

            if self.logicAnd:
                strResult += ' TEXT="Combination ' + self.getDuration().toString() + '"'
            else:
                strResult += ' TEXT="Alternatives"'
            strResult += '>\n'

            strResult += self.getDescriptionFreemind()

            for u in self.child:
                strResult += u.toFreemindNode()
                            
            strResult += '</node>\n'
        elif self.child:
            # only a single child
            strResult += self.child[0].toFreemindNode()

        return strResult


    def to_ical(self,cal):

        """  """

        if len(self.child) > 0:
            if self.logicAnd:
                summary = f'Combination: {self.title}{self.toStringShort()}'
                m = self.child[0]
            else:
                summary = f'Alternatives: {self.title}{self.toStringShort()}'
                m = self.getRepresentativeAlternative()

            if isinstance(m,TItem) and isinstance(self.dt,datetime):
                # day defined
                event = Event()
                event.add('dtstamp', datetime.now().astimezone(None))
                event.add('summary', summary)
            
                if self.dt.time() == time(0) or self.getDuration().seconds == 0 or (isinstance(m.dt,datetime) and m.dt.time() == time(0)):
                    # no time value defined
                    event.add('dtstart', self.dt.date())
                    event.add('dtend', self.dt.date() + timedelta(days=1))
                else:
                    event.add('dtstart', self.dt)
                    event.add('dtend', self.dt + self.getDuration())

                cal.add_component(event)

            else:
                print(f'error: {m} not defined', file=sys.stderr)


if __name__ == '__main__':

    print('Module Test: ' + __file__ + '\n')
    
    t = Combination([Unit('08:11:00;3.5;RB;25:00'),
                     Pause('20min'),
                     Unit(';3.5;RB aa;20:30'),
                     Note('AAAA'),
                     Unit(';3.5;RB;25:00'),
                     Pause('10min','Halt')])

    t.scale(2.0)
    t.append(Unit(';3.5;RY;25:00'))

    #t.setDate(datetime(2025, 1, 7, 8, 11).astimezone(None))

    print(t)
