#!/bin/bash
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements.  See the NOTICE file distributed with
# this work for additional information regarding copyright ownership.
# The ASF licenses this file to You under the Apache License, Version 2.0
# (the "License"); you may not use this file except in compliance with
# the License.  You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


##In order to be compatible with more operating systems,remove python2 dependency, replaced dependent ambari-python2, which can be customed.
if [ -L /usr/bin/python2 -o -f /usr/bin/python2 ]
then
  echo "/usr/bin/python2 exist"
else
  echo "/usr/bin/python2 doesn't exist, yum install -y ambari-python2 "
  yum install -y ambari-python2
fi				   
PYTHON_WRAPER_DIR="${ROOT}/usr/bin/"
PYTHON_WRAPER_TARGET="${PYTHON_WRAPER_DIR}/ambari-python-wrap"

# remove old python wrapper
rm -f "$PYTHON_WRAPER_TARGET"

AMBARI_PYTHON=""
python_binaries=( "/usr/bin/python" "/usr/bin/python2" "/usr/bin/python2.7" "/usr/bin/python2.6" )
for python_binary in "${python_binaries[@]}"
do
  $python_binary -c "import sys ; ver = sys.version_info ; sys.exit(not (ver >= (2,6) and ver<(3,0)))" 1>/dev/null 2>/dev/null

  if [ $? -eq 0 ] ; then
    AMBARI_PYTHON="$python_binary"
    break;
  fi
done

if [ -z "$AMBARI_PYTHON" ] ; then
  >&2 echo "Cannot detect python for ambari to use. Please manually set $PYTHON_WRAPER link to point to correct python binary"
else
  mkdir -p "$PYTHON_WRAPER_DIR"
  ln -s "$AMBARI_PYTHON" "$PYTHON_WRAPER_TARGET"
fi


#check lsb_release command available by hidatapulus
#todo:now only support redhat type os. other os todo
if ! [ -x "$(command -v lsb_release)" ]; then
  echo "lsb_release is not installed. try install redhat-lsb"
  if [ -x "$(command -v yum)" ]; then
     yum install -y redhat-lsb
	 if [ $? -ne 0 ] ; then
	   echo "try install kylin-lsb"
	   yum install -y kylin-lsb
     fi	
	 if [ $? -ne 0 ] ; then
	   echo "try install UnionTech-lsb"
	   yum install -y UnionTech-lsb
     fi	
	 if [ $? -ne 0 ] ; then
	   echo "try install openeuler-lsb"
	   yum install -y openeuler-lsb
     fi	
  fi 
fi
if ! [ -x "$(command -v lsb_release)" ]; then
  >&2 echo "Error: lsb_release is not installed." 
fi
lsb_release

#create /usr/bin/python by hidatapulus for centos8  
if [ -L /usr/bin/python -o -f /usr/bin/python ] 
then 
  echo "/usr/bin/python exist"
else
  echo "/usr/bin/python doesn't exist,create it "
  ln -s /usr/bin/python2 /usr/bin/python
fi
/usr/bin/python -c "import sys ; ver = sys.version_info ; sys.exit(not (ver >= (2,6) and ver<(3,0)))" 1>/dev/null 2>/dev/null
if [ $? -ne 0 ] ; then
  >&2 echo "/usr/bin/python version should be python2 and >=2.6,. Please check it !"
fi



