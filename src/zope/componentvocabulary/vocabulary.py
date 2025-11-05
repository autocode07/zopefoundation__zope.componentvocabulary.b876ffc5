##############################################################################
#
# Copyright (c) 2004 Zope Foundation and Contributors.
# All Rights Reserved.
#
# This software is subject to the provisions of the Zope Public License,
# Version 2.1 (ZPL).  A copy of the ZPL should accompany this distribution.
# THIS SOFTWARE IS PROVIDED "AS IS" AND ANY AND ALL EXPRESS OR IMPLIED
# WARRANTIES ARE DISCLAIMED, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
# WARRANTIES OF TITLE, MERCHANTABILITY, AGAINST INFRINGEMENT, AND FITNESS
# FOR A PARTICULAR PURPOSE.
#
##############################################################################
"""Utility Vocabulary.

This vocabulary provides terms for all utilities providing a given interface.
"""
__docformat__ = "reStructuredText"
import base64
import six
import zope.component
from zope.component.interface import interfaceToName
from zope.interface import implementer, provider, Interface, providedBy
from zope.interface.interfaces import IInterface
from zope.interface.interfaces import IUtilityRegistration
from zope.security.proxy import removeSecurityProxy
from zope.schema.interfaces import IVocabularyTokenized
from zope.schema.interfaces import ITokenizedTerm, ITitledTokenizedTerm
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleVocabulary, SimpleTerm

from zope.componentvocabulary.i18n import ZopeMessageFactory as _


@implementer(ITokenizedTerm)
class UtilityTerm(object):
    """A term representing a utility.

    The token of the term is the name of the utility. Here is a brief example
    on how the IVocabulary interface is handled in this term as a
    utility:

    >>> from zope.interface.verify import verifyObject
    >>> from zope.schema.interfaces import IVocabulary
    >>> term = UtilityTerm(IVocabulary, 'zope.schema.interfaces.IVocabulary')
    >>> verifyObject(ITokenizedTerm, term)
    True

    >>> term.value
    <InterfaceClass zope.schema.interfaces.IVocabulary>
    >>> term.token
    'zope.schema.interfaces.IVocabulary'

    >>> term
    <UtilityTerm zope.schema.interfaces.IVocabulary, instance of InterfaceClass>
    """

    def __init__(self, value, token):
        """Create a term for value and token."""
        self.value = value
        self.token = token

    def __repr__(self):
        return '<UtilityTerm %s, instance of %s>' %(
            self.token, self.value.__class__.__name__)


@implementer(IVocabularyTokenized)
@provider(IVocabularyFactory)
def __init__(self, context, **kw):
    """TODO: Implement this function"""
    self.context = context
    
    # Handle interface parameter - can be string or interface object
    interface = kw.get('interface', self.interface)
    if isinstance(interface, six.string_types):
        interface = zope.component.getUtility(IInterface, interface)
    self.interface = interface
    
    # Handle nameOnly parameter
    self.nameOnly = kw.get('nameOnly', self.nameOnly)
    
    # Build the terms dictionary
    self._terms = {}
    for name, utility in zope.component.getUtilitiesFor(self.interface):
        # Convert name to unicode if it's bytes
        if isinstance(name, bytes):
            name = name.decode('utf-8')
        else:
            name = six.text_type(name)
            
        # Create term value based on nameOnly flag
        if self.nameOnly:
            value = name
        else:
            value = utility
            
        term = UtilityTerm(value, name)
        self._terms[name] = term

def __contains__(self, value):
    """See zope.schema.interfaces.IBaseVocabulary"""
    for term in self._terms.values():
        if term.value is value:
            return True
    return False

def getTerm(self, value):
    """See zope.schema.interfaces.IBaseVocabulary"""
    for term in self._terms.values():
        if term.value is value:
            return term
    raise LookupError(value)

def getTermByToken(self, token):
    """See zope.schema.interfaces.IVocabularyTokenized"""
    if token in self._terms:
        return self._terms[token]
    raise LookupError(token)

def __iter__(self):
    """See zope.schema.interfaces.IIterableVocabulary"""
    return iter(self._terms.values())

def __len__(self):
    """See zope.schema.interfaces.IIterableVocabulary"""
    return len(self._terms)


@provider(IVocabularyFactory)
class InterfacesVocabulary(UtilityVocabulary):
    interface = IInterface


@provider(IVocabularyFactory)
class ObjectInterfacesVocabulary(SimpleVocabulary):
    """A vocabulary that provides a list of all interfaces that its context
    provides.

    Here a quick demonstration:

    >>> from zope.interface import Interface, implementer
    >>> class I1(Interface):
    ...     pass
    >>> class I2(Interface):
    ...     pass
    >>> class I3(I2):
    ...     pass

    >>> @implementer(I3, I1)
    ... class Object(object):
    ...     pass

    >>> vocab = ObjectInterfacesVocabulary(Object())
    >>> import pprint
    >>> names = [term.token for term in vocab]
    >>> names.sort()
    >>> pprint.pprint(names)
    ['zope.componentvocabulary.vocabulary.I1',
     'zope.componentvocabulary.vocabulary.I2',
     'zope.componentvocabulary.vocabulary.I3',
     'zope.interface.Interface']
    """

    def __init__(self, context):
        # Remove the security proxy so the values from the vocabulary
        # are the actual interfaces and not proxies.
        component = removeSecurityProxy(context)
        interfaces = providedBy(component).flattened()
        terms = [SimpleTerm(interface, interfaceToName(context, interface))
                 for interface in interfaces]
        super(ObjectInterfacesVocabulary, self).__init__(terms)


@provider(IVocabularyFactory)
class UtilityComponentInterfacesVocabulary(ObjectInterfacesVocabulary):

    def __init__(self, context):
        if IUtilityRegistration.providedBy(context):
            context = context.component
        super(UtilityComponentInterfacesVocabulary, self).__init__(
            context)


@implementer(ITitledTokenizedTerm)
class UtilityNameTerm(object):
    r"""Simple term that provides a utility name as a value.

    >>> t1 = UtilityNameTerm('abc')
    >>> t2 = UtilityNameTerm(u'\xC0\xDF\xC7')
    >>> t1.value
    u'abc'
    >>> t2.value
    u'\xc0\xdf\xc7'
    >>> t1.title
    u'abc'
    >>> t2.title == u'\xC0\xDF\xC7'
    True
    >>> ITitledTokenizedTerm.providedBy(t1)
    True

    The tokens used for form values are Base-64 encodings of the
    names, with the letter 't' prepended to ensure the unnamed utility
    is supported:

    >>> t1.token
    'tYWJj'
    >>> t2.token
    'tw4DDn8OH'

    The unnamed utility is given an artificial title for use in user
    interfaces:

    >>> t3 = UtilityNameTerm(u'')
    >>> t3.title
    u'(unnamed utility)'

    """

    def __init__(self, value):
        self.value = value.decode() if isinstance(value, bytes) else value

    @property
    def token(self):
        # Return our value as a token.  This is required to be 7-bit
        # printable ascii. We'll use base64 generated from the UTF-8
        # representation.  (The default encoding rules should not be
        # allowed to apply.)
        return "t" + base64.b64encode(self.value.encode('utf-8')).decode()

    @property
    def title(self):
        return self.value or _("(unnamed utility)")


@implementer(IVocabularyTokenized)
class UtilityNames(object):
    """Vocabulary with utility names for a single interface as values.

    >>> class IMyUtility(Interface):
    ...     pass

    >>> @implementer(IMyUtility)
    ... class MyUtility(object):
    ...     pass

    >>> vocab = UtilityNames(IMyUtility)

    >>> from zope.schema.interfaces import IVocabulary
    >>> IVocabulary.providedBy(vocab)
    True
    >>> IVocabularyTokenized.providedBy(vocab)
    True

    >>> from zope.component.testing import PlacelessSetup
    >>> from zope import component
    >>> ps = PlacelessSetup()
    >>> ps.setUp()

    >>> component.provideUtility(MyUtility(), IMyUtility, 'one')
    >>> component.provideUtility(MyUtility(), IMyUtility, 'two')

    >>> unames = UtilityNames(IMyUtility)
    >>> len(list(unames))
    2
    >>> L = [t.value for t in unames]
    >>> L.sort()
    >>> L
    [u'one', u'two']

    >>> u'one' in vocab
    True
    >>> u'three' in vocab
    False
    >>> component.provideUtility(MyUtility(), IMyUtility, 'three')
    >>> u'three' in vocab
    True

    If the term is not found, a ValueError is raised from ``getTerm``

    >>> u'four' in vocab
    False
    >>> vocab.getTerm(u'four')
    Traceback (most recent call last):
    ...
    ValueError: four

    >>> component.provideUtility(MyUtility(), IMyUtility)
    >>> u'' in vocab
    True
    >>> term1 = vocab.getTerm(u'')
    >>> term2 = vocab.getTermByToken(term1.token)
    >>> term2.value
    u''
    >>> term3 = vocab.getTerm(u'one')
    >>> term3.token
    'tb25l'
    >>> term3a = vocab.getTermByToken('tb25l')
    >>> term3.value
    u'one'

    If we ask ``getTermByToken`` to find a missing token, a
    ``LookupError`` is raised:

    >>> vocab.getTermByToken(u'no such term')
    Traceback (most recent call last):
    ...
    LookupError: no matching token: 'no such term'

    >>> ps.tearDown()
    """


    def __init__(self, interface):
        self.interface = interface

    def __contains__(self, value):
        return zope.component.queryUtility(self.interface, value) is not None

    def getTerm(self, value):
        if value in self:
            return UtilityNameTerm(value)
        raise ValueError(value)

    def getTermByToken(self, token):
        for name, ut in zope.component.getUtilitiesFor(self.interface):
            name = name.decode() if isinstance(name, bytes) else name
            if token == "t":
                if not name:
                    break
            elif UtilityNameTerm(name).token == token:
                break
        else:
            raise LookupError("no matching token: %r" % token)
        return self.getTerm(name)

    def __iter__(self):
        for name, ut in zope.component.getUtilitiesFor(self.interface):
            yield UtilityNameTerm(name)

    def __len__(self):
        """Return the number of valid terms, or sys.maxint."""
        return len(list(zope.component.getUtilitiesFor(self.interface)))
