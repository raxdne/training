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
from abc import ABC, abstractmethod
from typing import final

from training import config as config

# https://uibakery.io/regex-library/url-regex-python
url_pattern = "^https?:\\/\\/(?:www\\.)?[-a-zA-Z0-9@:%._\\+~#=]{1,256}\\.[a-zA-Z0-9()]{1,6}\\b(?:[-a-zA-Z0-9()@:%_\\+.~#?&\\/=]*)$"

re_garmin = re.compile('garmin:([0-9]+)')
prefix_garmin = 'https://connect.garmin.com/app/activity/'


class TCore(ABC):

    """ abstract class for all common core methods """

    def __init__(self,t=''):

        """  """

        self.id = id(self)
        self.title = str(t)
        self._descr = []
        self.color = None   # fill color
        self.scolor = None  # stroke color
        self.fText = False


    def __imul__(self,f):
        
        return self.scale(f)


    @abstractmethod
    def set(self,**kwargs):
        
        """ generic setter """

        pass

        
    @abstractmethod
    def getDuration(self, skipType=None):

        """  """
        
        pass


    @abstractmethod
    def scale(self,f,p=None):

        """  """

        pass


    @final
    def dup(self):

        """  """

        return copy.deepcopy(self)


    def toString(self):

        """  """

        return str(self)


    @abstractmethod
    def toCSV(self):

        """  """

        pass


    @abstractmethod
    def toSqlite(self):

        """  """

        pass


    @abstractmethod
    def to_ical(self,cal):

        """  """

        pass


    @abstractmethod
    def toFreemindNode(self):

        """  """

        pass


    def __repr__(self):

        return f'{self.__class__.__name__}({self.title!r},{self._descr!r})'


    @property
    def description(self):

        """  """

        return self._descr


    @description.setter
    def description(self, o=None):

        """  """

        if o is None or not o:
            self._descr = []
        elif isinstance(o,str):
            self._descr.append(o)
        elif isinstance(o,list):
            self._descr.extend(o)


    def hasDescription(self):

        """  """

        return (hasattr(self,'_descr') and self._descr is not None and len(self._descr) > 0)


    def setDescription(self,o=None):

        """ wrapper for legacy code only """

        self.description = o

        return self


    def appendDescription(self,o):

        """ wrapper for legacy code only """

        if o is None or len(o) < 1:
            pass
        elif not self._descr:
            self.description = o
        elif isinstance(o,str):
            self._descr.append(o)
        elif isinstance(o,list):
            self._descr.extend(o)

        return self


    def parseDescription(self,s):

        """  """

        """ https://stackoverflow.com/questions/45964731/how-to-parse-hierarchy-based-on-indents-with-python """

        indentation = []
        indentation.append(0)
        depth = 0
        r = []

        for line in s.splitlines():

            content = line.strip()
            indent = len(line) - len(content)

            if indent > indentation[-1]:
                depth += 1
                indentation.append(indent)

            elif indent < indentation[-1]:
                while indent < indentation[-1]:
                    depth -= 1
                    indentation.pop()

                if indent != indentation[-1]:
                    raise RuntimeError("Bad formatting")

            #print(f"{content} (depth: {depth})")
            _appendTo(depth,r,content)

        self.appendDescription(_fixIt(r))


    def getDescriptionString(self,o=None):

        """ returns a string of nested self._descr """

        r = ''

        if o is None:
            r += self.getDescriptionString(self._descr)
        elif isinstance(o,list) and len(o) == 2 and isinstance(o[0],str) and isinstance(o[1],list):
            r += ' {}'.format(o[0]) + self.getDescriptionString(o[1])
        elif isinstance(o,list) and len(o) > 0:
            for c in o:
                if isinstance(c,str) and len(c) > 0:
                    r += ' ' + c
                elif isinstance(c,list):
                    r += self.getDescriptionString(c)

        return r


    def getDescriptionSVG(self,o=None):

        """ returns a XML/SVG string of nested self.description """

        return self.getDescriptionString().replace("&", "&amp;").replace("\"", "&quot;").replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;")


    def getDescriptionHTML(self,o=None):

        """ returns a HTML string of nested self.description """

        r = ''

        if o is None:
            f = _flatten(self.description)
            if len(f) == 1:
                # only single item
                r += ' ' + _getLinks(f[0])
            elif len(f) > 1:
                r += '<ul>' + self.getDescriptionHTML(f) + '</ul>'
        elif isinstance(o,list) and len(o) == 2 and isinstance(o[0],str) and isinstance(o[1],list):
            # list item + childs
            r += '<li>' + _getLinks(o[0]) + '</li>\n'
            r += '<ul>' + self.getDescriptionHTML(o[1]) + '</ul>\n'
        elif isinstance(o,list) and len(o) > 0:
            # list items
            for c in o:
                if isinstance(c,str) and c:
                    r += '<li>' + _getLinks(c) + '</li>\n'
                elif isinstance(c,list):
                    r += self.getDescriptionHTML(c)

        return r


    def getDescriptionFreemind(self,o=None):

        """ returns a Freemind XML string of nested self.description """

        r = ''

        if o is None:
            r += self.getDescriptionFreemind(self.description)
        elif isinstance(o,str) and len(o) > 0:
            r += '<node TEXT="{}"'.format(o.replace("&", "&amp;").replace("\"", "&quot;").replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;"))
            if re.match(url_pattern, o):
                r += ' LINK="{}"'.format(o.replace("&", "&amp;").replace("\"", "&quot;").replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;"))
            r += '/>\n'
        elif isinstance(o,list) and len(o) == 2 and isinstance(o[0],str) and isinstance(o[1],list):
            """ tupel (str . list) """

            r += '<node FOLDED="{}" TEXT="{}"'.format('true',o[0])
            if re.match(url_pattern, o[0]):
                r += ' LINK="{}"'.format(o[0].replace("&", "&amp;").replace("\"", "&quot;").replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;"))
            r += '>\n'

            for c in o[1:]:
                r += self.getDescriptionFreemind(c)

            r += '</node>\n'

        elif isinstance(o,list) and len(o) > 0:
            """ a list, but single element only """
            for c in o:
                r += self.getDescriptionFreemind(c)

        return r


    def getDescriptionXML(self):

        """  """

        return self.getDescriptionString().replace("&", "&amp;").replace("\"", "&quot;").replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;")


    def getTitleXML(self):

        """  """

        return self.title.replace("&", "&amp;").replace("\"", "&quot;").replace("'", "&apos;").replace("<", "&lt;").replace(">", "&gt;")


    @final
    def toHtmlFile(self):

        """ returns html/body + content """

        strResult = '<!doctype html public "-//IETF//DTD HTML 4.0//EN">'

        strResult += "<html>"

        strResult += "<head>"

        strResult += '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>'

        strResult += f'<title>{self.getTitleXML()}</title>'

        strResult += config.style

        strResult += config.script

        strResult += "</head>\n<body>\n"

        strResult += f'<h1>{self.getTitleXML()}</h1>'

        if self.fText:
            if callable(getattr(self, 'toHtmlTableOfContent', None)):
                strResult += '<pre>' + self.toHtmlTableOfContent() + '</pre>\n'
        else:
            strResult += '<div style="text-align: center;margin: 40px;">' + self.toSVGGanttChart() + '</div>\n'

        strResult += self.toHtmlTable()

        if not self.fText:
            strResult += f'<section {config.getClass(__name__)}>'
            strResult += '<div class="header">' + self.getTitleXML() + self.getDateString() + '</div>\n'
            strResult += '<div style="text-align: center;margin: 40px;">' + self.toSVGDiagram() + '</div>\n'
            strResult += '</section>\n'

        strResult += config.footer

        strResult += "</body>\n</html>"

        return strResult


def _getLinks(s):

    """ returns an augmented HTML string of s """

    r = s

    m = re.search(re_garmin,s)
    if m is not None:
        r = _getLinks(s[:m.span()[0]])
        r += f' <a target="_blank" href="{prefix_garmin}{s[m.span()[0]:m.span()[1]]}">Garmin</a>'
        r += _getLinks(s[m.span()[1]:])

    m = re.search(url_pattern,r)
    if m is not None:
        rr = r[:m.span()[0]]
        rr += f' <a target="_blank" href="{r[m.span()[0]:m.span()[1]]}">{r[m.span()[0]:m.span()[1]]}</a>'
        rr += _getLinks(r[m.span()[1]:])
        r = rr

    # REQ: detect Hash tags

    return r


def _fixIt(o=[]):

    """ fix nesting """

    r = []

    if isinstance(o,list) and len(o) == 1 and isinstance(o[0],list):
        return _fixIt(o[0])
    elif isinstance(o[0],str):
        for e in o[1:]:
            if isinstance(e,list) and len(e) == 1 and isinstance(e[0],str):
                r.append(e[0])
            elif isinstance(e,list):
                r.append(_fixIt(e))

        return [o[0],r]
    else:
        return o


def _appendTo(intDepth=0,o=[],s=''):

    # search for last element where depth < intDepth => parent list

    l = o
    d = 0
    while d < intDepth and isinstance(l[-1],list):
        l = l[-1]
        d += 1

    l.append([s])


def _flatten(o):

    """ returns a string of nested description """

    r=[]

    if o is None or len(o) < 1:
        pass
    elif isinstance(o,str):
        r = re.split(r'[\t ]*,[\t ]*',o)
    elif isinstance(o,list):
        for c in o:
            if isinstance(c,str):
                rr = re.split(r'[\t ]*,[\t ]*',c)
                if len(rr) > 1:
                    r.extend(rr)
                else:
                    r.append(c)
            elif isinstance(c,list):
                r.extend(_flatten(c))

    return r

