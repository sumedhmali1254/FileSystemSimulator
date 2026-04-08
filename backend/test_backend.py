
from .filesystem import FileSystem
import os

def test_fs():
    disk_path = "test_disk.bin"
    if os.path.exists(disk_path):
        os.remove(disk_path)
    
    fs = FileSystem(disk_path)
    print("Formatting...")
    assert fs.format() == True
    
    print("Mounting...")
    assert fs.mount() == True
    
    print("Creating directory 'test_dir'...")
    res = fs.create_directory("/", "test_dir")
    if not res: print(f"Error: {fs.error}")
    assert res == True
    
    print("Creating file 'test_file' in 'test_dir'...")
    res = fs.create_file("/test_dir", "test_file")
    if not res: print(f"Error: {fs.error}")
    assert res == True
    
    print("Writing to 'test_file'...")
    content = "Hello, File System!"
    assert fs.write_file("/test_dir", "test_file", content) == True
    
    print("Reading from 'test_file'...")
    read_back = fs.read_file("/test_dir", "test_file")
    print(f"Read: '{read_back}'")
    assert read_back == content
    
    print("Listing directory 'test_dir'...")
    listing = fs.list_directory("/test_dir")
    print(f"Listing: {listing}")
    assert len(listing) == 1
    assert listing[0]['name'] == 'test_file'
    
    print("FS Info:")
    info = fs.get_fs_info()
    print(info)
    
    print("Unmounting...")
    fs.unmount()
    
    if os.path.exists(disk_path):
        os.remove(disk_path)
    print("Test passed!")

if __name__ == "__main__":
    test_fs()
