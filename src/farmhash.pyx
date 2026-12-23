#cython: infer_types=True
#cython: embedsignature=True
#cython: binding=False
#cython: language_level=3
#cython: freethreading_compatible=True
#distutils: language=c++

"""
Python wrapper for FarmHash
"""

__author__      = "Eugene Scherba"
__email__       = "escherba+cityhash@gmail.com"
__version__     = '0.4.11'
__all__         = [
    "FarmHash32",
    "FarmHash32WithSeed",
    "Fingerprint32",
    "FarmHash64",
    "FarmHash64WithSeed",
    "FarmHash64WithSeeds",
    "Fingerprint64",
    "FarmHash128",
    "FarmHash128WithSeed",
    "Fingerprint128",
]


cdef extern from * nogil:
    ctypedef unsigned long int uint32_t
    ctypedef unsigned long long int uint64_t


cdef extern from "<utility>" namespace "std" nogil:
    cdef cppclass pair[T, U]:
        T first
        U second
        pair()
        pair(pair&)
        pair(T&, U&)
        bint operator == (pair&, pair&)
        bint operator != (pair&, pair&)
        bint operator <  (pair&, pair&)
        bint operator >  (pair&, pair&)
        bint operator <= (pair&, pair&)
        bint operator >= (pair&, pair&)


cdef extern from "Python.h":
    # Note that following functions can potentially raise an exception,
    # thus they cannot be declared 'nogil'. Also, PyUnicode_AsUTF8AndSize() can
    # potentially allocate memory inside in unlikely case of when underlying
    # unicode object was stored as non-utf8 and utf8 wasn't requested before.
    const char* PyUnicode_AsUTF8AndSize(object obj, Py_ssize_t* length) except NULL


cdef extern from "farm.h" nogil:
    ctypedef pair[uint64_t, uint64_t] uint128_t
    cdef uint32_t c_Hash32 "util::Hash32" (const char *buff, size_t length)
    cdef uint32_t c_Fingerprint32 "util::Fingerprint32" (const char *buff, size_t length)
    cdef uint32_t c_Hash32WithSeed "util::Hash32WithSeed" (const char *buff, size_t length, uint32_t seed)
    cdef uint64_t c_Hash64 "util::Hash64" (const char *buff, size_t length)
    cdef uint64_t c_Fingerprint64 "util::Fingerprint64" (const char *buff, size_t length)
    cdef uint64_t c_Hash64WithSeed "util::Hash64WithSeed" (const char *buff, size_t length, uint64_t seed)
    cdef uint64_t c_Hash64WithSeeds "util::Hash64WithSeeds" (const char *buff, size_t length, uint64_t seed0, uint64_t seed1)
    cdef uint128_t c_Hash128 "util::Hash128" (const char *s, size_t length)
    cdef uint128_t c_Fingerprint128 "util::Fingerprint128" (const char *s, size_t length)
    cdef uint128_t c_Hash128WithSeed "util::Hash128WithSeed" (const char *s, size_t length, uint128_t seed)


from cpython cimport long

from cpython.buffer cimport PyObject_CheckBuffer
from cpython.buffer cimport PyObject_GetBuffer
from cpython.buffer cimport PyBuffer_Release
from cpython.buffer cimport PyBUF_SIMPLE

from cpython.unicode cimport PyUnicode_Check
from cpython.long cimport PyLong_FromUnsignedLongLong

from cpython.bytes cimport PyBytes_Check
from cpython.bytes cimport PyBytes_GET_SIZE
from cpython.bytes cimport PyBytes_AS_STRING



cdef object _type_error(argname: str, expected: object, value: object):
    return TypeError(
        "Argument '%s' has incorrect type: expected %s, got '%s' instead" %
        (argname, expected, type(value).__name__)
    )


cdef inline int _get_input(object data, Py_buffer* buf, const char** ptr,
                           Py_ssize_t* length) except -1:
    """Point ptr and length at the bytes to hash.

    Returns 1 if a buffer was acquired, which the caller must release with
    PyBuffer_Release(buf), and 0 otherwise. A str is hashed as UTF-8.
    """
    if PyUnicode_Check(data):
        ptr[0] = PyUnicode_AsUTF8AndSize(data, length)
        return 0
    if PyBytes_Check(data):
        ptr[0] = <const char*>PyBytes_AS_STRING(data)
        length[0] = PyBytes_GET_SIZE(data)
        return 0
    if PyObject_CheckBuffer(data):
        PyObject_GetBuffer(data, buf, PyBUF_SIMPLE)
        ptr[0] = <const char*>buf.buf
        length[0] = buf.len
        return 1
    raise _type_error("data", ["basestring", "buffer"], data)


cdef inline int _check_seed128(object seed) except -1:
    """Accept exactly int for 128-bit seeds.

    Not bool, int subclasses or NumPy integers: this matches releases up to
    0.4.10, and is checked here rather than through a `seed: int` annotation,
    whose meaning differs between Cython versions.
    """
    if type(seed) is not int:
        raise TypeError(
            "Argument 'seed' has incorrect type (expected int, got %s)" %
            type(seed).__name__)
    return 0


def FarmHash32(data) -> int:
    """Obtain a 32-bit hash from input data.

    :param data: input data (string, bytes, or buffer object)
    :return: an integer representing a 32-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef uint32_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash32(ptr, length)
    if release:
        PyBuffer_Release(&buf)
    return result


def Fingerprint32(data) -> int:
    """Obtain a 32-bit hardware-independent fingerprint.

    :param data: input data (string, bytes, or buffer object)
    :return: an integer representing a 32-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef uint32_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Fingerprint32(ptr, length)
    if release:
        PyBuffer_Release(&buf)
    return result


def FarmHash32WithSeed(data, uint32_t seed=0U) -> int:
    """Obtain a 32-bit hash using a seed.

    :param data: input data (string, bytes, or buffer object)
    :param seed: seed value (a 32-bit integer, defaults to 0)
    :return: an integer representing a 32-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    :raises OverflowError: if seed cannot be converted to unsigned int32
    """

    cdef Py_buffer buf
    cdef uint32_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash32WithSeed(ptr, length, seed)
    if release:
        PyBuffer_Release(&buf)
    return result


def FarmHash64(data) -> int:
    """Obtain a 64-bit hash from input data.

    :param data: input data (string, bytes, or buffer object)
    :return: an integer representing a 64-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef uint64_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash64(ptr, length)
    if release:
        PyBuffer_Release(&buf)
    return result


def Fingerprint64(data) -> int:
    """Obtain a 64-bit hardware-independent fingerprint.

    :param data: input data (string, bytes, or buffer object)
    :return: an integer representing a 64-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef uint64_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Fingerprint64(ptr, length)
    if release:
        PyBuffer_Release(&buf)
    return result


def FarmHash64WithSeed(data, uint64_t seed=0ULL) -> int:
    """Obtain a 64-bit hash using a seed.

    :param data: input data (string, bytes, or buffer object)
    :param seed: seed value (a 64-bit integer, defaults to 0)
    :return: an integer representing a 64-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    :raises OverflowError: if seed cannot be converted to unsigned int64
    """
    cdef Py_buffer buf
    cdef uint64_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash64WithSeed(ptr, length, seed)
    if release:
        PyBuffer_Release(&buf)
    return result


def FarmHash64WithSeeds(data, uint64_t seed0=0LL, uint64_t seed1=0LL) -> int:
    """Obtain a 64-bit hash using two seeds.

    :param data: input data (string, bytes, or buffer object)
    :param seed0: first seed (a 64-bit integer, defaults to 0)
    :param seed1: second seed (a 64-bit integer, defaults to 0)
    :return: an integer representing a 64-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    :raises OverflowError: if seed cannot be converted to unsigned int64
    """
    cdef Py_buffer buf
    cdef uint64_t result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash64WithSeeds(ptr, length, seed0, seed1)
    if release:
        PyBuffer_Release(&buf)
    return result


def FarmHash128(data) -> int:
    """Obtain a 128-bit hash from input data.

    :param data: input data (string, bytes, or buffer object)
    :return: an integer representing a 128-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef pair[uint64_t, uint64_t] result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash128(ptr, length)
    if release:
        PyBuffer_Release(&buf)
    first = <object>PyLong_FromUnsignedLongLong(result.first)
    second = <object>PyLong_FromUnsignedLongLong(result.second)
    return (first << 64ULL) + second


def Fingerprint128(data) -> int:
    """Obtain a 128-bit hardware-independent fingerprint.

    :param data: input data (string, bytes, or buffer object)
    :return: an integer representing a 128-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef pair[uint64_t, uint64_t] result
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Fingerprint128(ptr, length)
    if release:
        PyBuffer_Release(&buf)
    first = <object>PyLong_FromUnsignedLongLong(result.first)
    second = <object>PyLong_FromUnsignedLongLong(result.second)
    return (first << 64ULL) + second


def FarmHash128WithSeed(data, seed=0) -> int:
    """Obtain a 128-bit hash using a seed.

    :param data: input data (string, bytes, or buffer object)
    :param seed: seed value (defaults to 0)
    :return: an integer representing a 128-bit hash of the input
    :raises TypeError: if data is not of one of input types
    :raises BufferError: if input buffer is not C-contiguous
    """
    cdef Py_buffer buf
    cdef pair[uint64_t, uint64_t] result
    cdef pair[uint64_t, uint64_t] tseed
    cdef const char* ptr
    cdef Py_ssize_t length
    cdef bint release

    _check_seed128(seed)
    tseed.first = seed >> 64ULL
    tseed.second = seed & ((1ULL << 64ULL) - 1ULL)

    release = _get_input(data, &buf, &ptr, &length)
    result = c_Hash128WithSeed(ptr, length, tseed)
    if release:
        PyBuffer_Release(&buf)
    first = <object>PyLong_FromUnsignedLongLong(result.first)
    second = <object>PyLong_FromUnsignedLongLong(result.second)
    return (first << 64ULL) + second
